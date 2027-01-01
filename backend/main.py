import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from google import genai
from google.genai import types

if __package__:
    from .pdf_generator import build_brief_pdf
    from .schemas import (
        DecisionLogEntry,
        ProjectRequest,
        RawAnalysisResponse,
        RawProjectBrief,
        RefinedBriefResponse,
        RefineRequest,
        RequirementAnalysis,
    )
    from .validator import compute_post_refinement_score, validate_and_enrich_analysis
else:
    from pdf_generator import build_brief_pdf
    from schemas import (
        DecisionLogEntry,
        ProjectRequest,
        RawAnalysisResponse,
        RawProjectBrief,
        RefinedBriefResponse,
        RefineRequest,
        RequirementAnalysis,
    )
    from validator import compute_post_refinement_score, validate_and_enrich_analysis

# Load local .env if present (Render/cloud hosts inject env vars directly)
load_dotenv(Path(__file__).with_name(".env"))

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"
_default_fallbacks = "gemini-3.5-flash-lite,gemini-3.6-flash"
FALLBACK_MODELS = [
    m.strip()
    for m in os.getenv("GEMINI_FALLBACK_MODELS", _default_fallbacks).split(",")
    if m.strip()
]
MODEL_CANDIDATES = list(dict.fromkeys([DEFAULT_MODEL] + FALLBACK_MODELS))
ALLOW_VERCEL_PREVIEWS = os.getenv("ALLOW_VERCEL_PREVIEWS", "true").lower() == "true"

# Parse comma-separated CORS origins from env, with sensible defaults
_default_origins = [
    "https://breifly-ai-five.vercel.app",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
_env_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]
ALLOWED_ORIGINS = list(dict.fromkeys(_default_origins + _env_origins))

# Lazy client init so /health still responds cleanly during deploy checks
_gemini_client: Optional[genai.Client] = None


def get_gemini_client() -> genai.Client:
    global _gemini_client
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY is not configured on the backend server. Add it to your Render environment variables or backend/.env file.",
        )
    if _gemini_client is None:
        _gemini_client = genai.Client(api_key=api_key)
    return _gemini_client


def _safe_error_text(error: Exception) -> str:
    """Return a concise, secret-scrubbed error summary for debugging."""
    import re

    msg = str(error).strip().replace("\n", " ")
    msg = re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "[REDACTED_KEY]", msg)
    msg = re.sub(r"key=[^&\s\"']+", "key=[REDACTED]", msg)
    return msg[:260]


def _parse_json_text(raw_text: str) -> dict:
    """Parse JSON safely even if wrapped in markdown code fences."""
    text = (raw_text or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return json.loads(text)


def _supports_temperature(model_name: str) -> bool:
    """Gemini 3.8+ models reject deprecated temperature/top_p/top_k parameters."""
    return model_name.startswith(("gemini-1.", "gemini-2."))


def _build_json_config(schema_cls, model_name: str, use_schema: bool = True) -> types.GenerateContentConfig:
    kwargs = {"response_mime_type": "application/json"}
    if use_schema and schema_cls is not None:
        kwargs["response_schema"] = schema_cls
    if _supports_temperature(model_name):
        kwargs["temperature"] = 0.2
    return types.GenerateContentConfig(**kwargs)


def _is_retryable_model_error(error: Exception) -> bool:
    """Return True for per-model quota, overload, or unavailable errors worth failing over."""
    upper = str(error).upper()
    return any(
        token in upper
        for token in (
            "429",
            "RESOURCE_EXHAUSTED",
            "QUOTA",
            "503",
            "UNAVAILABLE",
            "OVERLOADED",
            "NOT_FOUND",
            "404",
        )
    )


def _generate_with_single_model(client: genai.Client, prompt: str, schema_cls, model_name: str):
    """Try structured response_schema first; fall back to JSON-mode on schema rejection (not quota errors)."""
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=_build_json_config(schema_cls, model_name, use_schema=True),
        )
        if not response.text:
            raise ValueError("Empty response from Gemini.")
        return schema_cls.model_validate(_parse_json_text(response.text))
    except Exception as first_error:
        if _is_retryable_model_error(first_error):
            raise
        print(f"Structured schema call failed ({model_name}): {_safe_error_text(first_error)}")
        schema_hint = json.dumps(schema_cls.model_json_schema())
        fallback_prompt = (
            f"{prompt}\n\n"
            "Return ONLY a single valid JSON object matching this exact JSON Schema (no markdown fences, no commentary):\n"
            f"{schema_hint}"
        )
        response = client.models.generate_content(
            model=model_name,
            contents=fallback_prompt,
            config=_build_json_config(schema_cls, model_name, use_schema=False),
        )
        if not response.text:
            raise ValueError("Empty response from Gemini on JSON fallback.")
        return schema_cls.model_validate(_parse_json_text(response.text))


def _generate_structured_json(client: genai.Client, prompt: str, schema_cls, model_name: str):
    """Call primary model, failing over through MODEL_CANDIDATES on 429/503/unavailable errors."""
    candidates = list(dict.fromkeys([model_name] + MODEL_CANDIDATES))
    last_error: Optional[Exception] = None
    for candidate in candidates:
        try:
            parsed = _generate_with_single_model(client, prompt, schema_cls, candidate)
            return parsed, candidate
        except Exception as err:
            last_error = err
            print(f"Model {candidate} failed: {_safe_error_text(err)}")
            if not _is_retryable_model_error(err):
                raise
    assert last_error is not None
    raise last_error


def _format_brief_markdown(brief: RefinedBriefResponse) -> str:
    def section(title: str, items: list[str], empty: str = "_None specified yet._") -> str:
        lines = [f"## {title}"]
        if not items:
            lines.append(empty)
        else:
            lines.extend([f"- {item}" for item in items])
        return "\n".join(lines)

    parts = [
        f"# {brief.project_title}",
        f"> **{brief.status_label}**  ",
        f"> Clarity Score: {brief.clarity_score_before}/100 → {brief.clarity_score_after}/100  ",
        f"> Generated: {brief.generated_at}",
        "",
        "## 1. Executive Overview",
        brief.executive_overview,
        "",
        section("2. Objectives", brief.objectives),
        "",
        section("3. Target Users & Roles", brief.target_users),
        "",
        section("4. In-Scope Deliverables", brief.in_scope),
        "",
        section("5. Out of Scope / Deferred", brief.out_of_scope, "_No exclusions recorded yet._"),
        "",
        section("6. Confirmed Functional Requirements", brief.confirmed_functional_requirements),
        "",
        section("7. Non-Functional Considerations", brief.non_functional_considerations),
        "",
        section("8. Constraints", brief.constraints),
        "",
        section(
            "9. Assumptions Requiring Approval",
            brief.assumptions_requiring_approval,
            "_No unapproved assumptions remaining._",
        ),
        "",
        section(
            "10. Unresolved Questions & Open Items",
            brief.unresolved_questions,
            "_All clarification questions addressed._",
        ),
        "",
        section(
            "11. Suggested Technology Direction (AI Suggestion — Not Confirmed)",
            brief.suggested_tech_direction,
        ),
        "",
        section("12. Expected Outcomes & Success Criteria", brief.expected_outcomes),
    ]
    return "\n".join(parts)


app = FastAPI(
    title="BRIEFLY AI API",
    description="AI-powered requirement clarification and traceable project brief generation by Team ClarityX.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=r"https://.*\.vercel\.app" if ALLOW_VERCEL_PREVIEWS else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "service": "BRIEFLY AI Backend",
        "team": "ClarityX",
        "version": "2.0.0",
        "status": "running",
        "endpoints": ["/health", "/analyze", "/refine", "/export-pdf"],
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "model": DEFAULT_MODEL,
        "fallback_models": FALLBACK_MODELS,
    }


@app.post("/analyze", response_model=RequirementAnalysis)
def analyze_project(request: ProjectRequest):
    client = get_gemini_client()

    prompt = f"""
You are BRIEFLY AI, a careful software requirements analyst.
Your core rule: NEVER guess what a client means or present assumptions as confirmed facts.

Analyze this project request:
\"\"\"{request.idea}\"\"\"

Classify findings into the four strict statuses inside `items`:
1. `explicit`:
   - ONLY facts directly stated in the request text.
   - `evidence_quote` MUST be an exact, short verbatim phrase copied directly from the request text.
   - If you cannot copy a verbatim supporting phrase, do NOT use `explicit` — use `inferred` instead.
2. `inferred`:
   - Plausible suggestions or assumptions the client did NOT state.
   - Clearly phrase them as suggestions requiring confirmation. Set `evidence_quote` to null.
3. `unclear`:
   - Vague, subjective, or ambiguous terms/statements (e.g., "modern", "fast", "easy to use", "scalable", "secure", "like Uber") that need measurable meaning.
   - Set `evidence_quote` to the exact vague phrase from the request.
4. `missing`:
   - Critical project details absent from the request (target users/roles, platform, payments, authentication/security, integrations, budget, timeline, non-functional requirements, success criteria — only when relevant to this project).
   - Set `evidence_quote` to `""`.

Also produce `clarification_questions`:
- 4 to 7 concise, domain-specific questions linked directly to the `unclear` or `missing` items.
- Do NOT ask questions already answered in the request.
- Assign `priority`:
  - `high`: affects scope, core architecture, security, cost, or delivery risk.
  - `medium`: important for workflows, UX, or integrations.
  - `low`: nice-to-have or polish details.
- Include a short `why_it_matters` sentence explaining the impact of answering.

Additional strict rules:
- Tailor strictly to the user's actual request; do NOT assume every project needs logins, payments, or file uploads unless relevant.
- Keep titles concise (under 15 words) and understandable to non-technical clients.
- When the request does not provide evidence, explicitly mark the detail as `missing` rather than inventing it.
"""

    try:
        raw_analysis, used_model = _generate_structured_json(
            client=client,
            prompt=prompt,
            schema_cls=RawAnalysisResponse,
            model_name=DEFAULT_MODEL,
        )
    except HTTPException:
        raise
    except Exception as error:
        safe_msg = _safe_error_text(error)
        print(f"Gemini analysis error ({MODEL_CANDIDATES}): {safe_msg}")
        raise HTTPException(
            status_code=502,
            detail=f"Gemini error across {MODEL_CANDIDATES}: {safe_msg}",
        )

    return validate_and_enrich_analysis(
        original_text=request.idea,
        raw=raw_analysis,
        model_used=used_model,
    )


@app.post("/refine", response_model=RefinedBriefResponse)
def refine_project(request: RefineRequest):
    client = get_gemini_client()

    # Collect decision history deterministically from human-review inputs
    decision_history: list[DecisionLogEntry] = []
    confirmed_items_text: list[str] = []
    rejected_items_text: list[str] = []
    pending_assumptions_text: list[str] = []

    for item in request.reviewed_items:
        label = f"[{item.category}] {item.title}"
        if item.detail:
            label += f" — {item.detail}"

        if item.review_state == "rejected":
            rejected_items_text.append(label)
            decision_history.append(
                DecisionLogEntry(action="Rejected", item=item.title, note="Excluded by reviewer.")
            )
        elif item.review_state in ("confirmed", "edited"):
            confirmed_items_text.append(label)
            action_label = "Edited & Confirmed" if item.review_state == "edited" else "Confirmed"
            decision_history.append(
                DecisionLogEntry(action=action_label, item=item.title, note=f"Approved from {item.status} list.")
            )
        elif item.status == "explicit":
            confirmed_items_text.append(label)
        elif item.status == "inferred":
            pending_assumptions_text.append(label)

    # Support both rich `questions` list and legacy `answers` dict
    qa_lines: list[str] = []
    unresolved_inputs: list[str] = []

    if request.questions:
        for q in request.questions:
            cleaned_answer = q.answer.strip()
            if q.deferred:
                unresolved_inputs.append(f"{q.question} (Deferred by reviewer)")
                decision_history.append(
                    DecisionLogEntry(action="Deferred", item=q.linked_gap or q.question, note="Kept open for client decision.")
                )
            elif cleaned_answer:
                qa_lines.append(f"- Q ({q.priority} | {q.linked_gap}): {q.question}\n  Answer: {cleaned_answer}")
                decision_history.append(
                    DecisionLogEntry(action="Answered", item=q.linked_gap or q.question, note=cleaned_answer)
                )
            else:
                unresolved_inputs.append(q.question)
    elif request.answers:
        for key, value in request.answers.items():
            if str(value).strip():
                qa_lines.append(f"- Question {key}: {str(value).strip()}")
                decision_history.append(
                    DecisionLogEntry(action="Answered", item=f"Question {key}", note=str(value).strip())
                )

    prompt = f"""
You are BRIEFLY AI, creating a traceable, client-ready DRAFT project brief.
Follow strict honesty rules: NEVER turn unapproved assumptions or unanswered questions into confirmed requirements.

Original project request:
\"\"\"{request.idea}\"\"\"

Project title hint: {request.project_title or "Derive from request"}

Confirmed / Approved items (from original explicit text or reviewer confirmation):
{chr(10).join(f"- {x}" for x in confirmed_items_text) or "- Only facts directly stated in the original request."}

Rejected / Excluded items (must go into out_of_scope, NOT in_scope):
{chr(10).join(f"- {x}" for x in rejected_items_text) or "- None"}

Unapproved assumptions still awaiting client confirmation:
{chr(10).join(f"- {x}" for x in pending_assumptions_text) or "- None"}

Clarification answers provided by the user:
{chr(10).join(qa_lines) or "- No clarification answers provided yet."}

Unresolved / deferred questions (must remain listed in unresolved_questions):
{chr(10).join(f"- {x}" for x in unresolved_inputs) or "- None"}

Instructions:
- Produce structured, crisp, practical bullet points in every list.
- In `suggested_tech_direction`, clearly prefix each bullet with "Suggestion:" so readers know it is NOT confirmed.
- Keep `assumptions_requiring_approval` separate from `confirmed_functional_requirements`.
- Preserve any unresolved or deferred items inside `unresolved_questions`.
- If a detail (e.g., budget, timeline, target users) was not provided, state clearly that it is pending confirmation rather than inventing a value.
"""

    try:
        raw_brief, used_model = _generate_structured_json(
            client=client,
            prompt=prompt,
            schema_cls=RawProjectBrief,
            model_name=DEFAULT_MODEL,
        )
    except HTTPException:
        raise
    except Exception as error:
        safe_msg = _safe_error_text(error)
        print(f"Gemini refinement error ({MODEL_CANDIDATES}): {safe_msg}")
        raise HTTPException(
            status_code=502,
            detail=f"Gemini error across {MODEL_CANDIDATES}: {safe_msg}",
        )

    score_after = compute_post_refinement_score(
        idea=request.idea,
        reviewed_items=request.reviewed_items,
        questions=request.questions,
        initial_score=request.initial_clarity_score,
    )

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Ensure deterministic preservation of deferred/unanswered items
    merged_unresolved = list(dict.fromkeys(raw_brief.unresolved_questions + unresolved_inputs))

    brief = RefinedBriefResponse(
        status_label="DRAFT — Pending Human Approval",
        project_title=raw_brief.project_title.strip() or request.project_title or "Project Brief",
        executive_overview=raw_brief.executive_overview.strip(),
        objectives=raw_brief.objectives,
        target_users=raw_brief.target_users,
        in_scope=raw_brief.in_scope,
        out_of_scope=raw_brief.out_of_scope,
        confirmed_functional_requirements=raw_brief.confirmed_functional_requirements,
        non_functional_considerations=raw_brief.non_functional_considerations,
        constraints=raw_brief.constraints,
        assumptions_requiring_approval=raw_brief.assumptions_requiring_approval,
        unresolved_questions=merged_unresolved,
        suggested_tech_direction=raw_brief.suggested_tech_direction,
        expected_outcomes=raw_brief.expected_outcomes,
        decision_history=decision_history,
        clarity_score_before=request.initial_clarity_score,
        clarity_score_after=score_after,
        refined_brief_markdown="",
        generated_at=generated_at,
        model_used=used_model,
    )
    brief.refined_brief_markdown = _format_brief_markdown(brief)
    return brief


@app.post("/export-pdf")
def export_brief_pdf(brief: RefinedBriefResponse):
    try:
        pdf_stream = build_brief_pdf(brief)
        safe_filename = "".join(
            ch if ch.isalnum() or ch in ("-", "_") else "-"
            for ch in brief.project_title.strip()
        ).strip("-")[:60] or "BRIEFLY-AI-Project-Brief"
        return StreamingResponse(
            pdf_stream,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{safe_filename}.pdf"'
            },
        )
    except Exception as error:
        print(f"PDF export error: {error}")
        raise HTTPException(status_code=500, detail="Unable to generate PDF export.")
