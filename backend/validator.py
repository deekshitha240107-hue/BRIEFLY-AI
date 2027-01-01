import re
from typing import Iterable

if __package__:
    from .schemas import (
        AmbiguityFlag,
        AnalyzedItem,
        ClarificationQuestion,
        DimensionCoverage,
        PriorityLevel,
        QuestionAnswerInput,
        RawAnalysisResponse,
        RequirementAnalysis,
        ReviewedItemInput,
    )
else:
    from schemas import (
        AmbiguityFlag,
        AnalyzedItem,
        ClarificationQuestion,
        DimensionCoverage,
        PriorityLevel,
        QuestionAnswerInput,
        RawAnalysisResponse,
        RequirementAnalysis,
        ReviewedItemInput,
    )

# Ambiguous/vague terms flagged deterministically (Proposal Section 5 & 6)
VAGUE_TERMS: list[tuple[str, str]] = [
    ("modern", "Define visual references, layout expectations, or specific UI standards."),
    ("fast", "Specify target load time, response latency, or user volume (e.g., < 2s page load)."),
    ("quick", "Clarify expected speed or turnaround target in measurable units."),
    ("easy to use", "Identify target user skill level, accessibility needs, or key task-flow goals."),
    ("user-friendly", "Define onboarding expectations, device focus, or usability criteria."),
    ("simple", "Clarify what workflows should be included vs intentionally omitted for MVP."),
    ("scalable", "Specify expected concurrent users, growth timeline, or data volume."),
    ("secure", "Specify authentication method, data sensitivity, roles, or compliance requirements."),
    ("cheap", "Provide a target budget range for build and monthly hosting costs."),
    ("low cost", "Provide an approximate budget range or preferred free-tier constraints."),
    ("soon", "Provide a target launch date, milestone, or delivery window."),
    ("asap", "Confirm concrete deadline and MVP cutoff date."),
    ("smart", "Describe the exact automation, rule, or AI behavior expected."),
    ("ai-powered", "Define the specific AI task, input/output, accuracy needs, and fallback behavior."),
    ("seamless", "Describe which integrations, devices, or handoffs must work without manual steps."),
    ("real-time", "Clarify acceptable update delay (e.g., instant push vs polling every few seconds)."),
    ("robust", "Specify reliability, uptime, error recovery, or backup expectations."),
    ("clean", "Share aesthetic preferences or reference sites representing the desired style."),
    ("like uber", "List which specific features apply (tracking, pricing, ratings, driver apps, etc.)."),
    ("like airbnb", "List which specific features apply (listings, search, bookings, payouts, reviews)."),
    ("like amazon", "List which specific features apply (catalog, cart, payments, inventory, shipping)."),
]

# Key project dimensions checked for coverage (Proposal Section 3 & 4)
DIMENSION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Target Users / Roles": (
        "user", "customer", "client", "student", "teacher", "instructor",
        "admin", "doctor", "patient", "vendor", "driver", "restaurant",
        "buyer", "seller", "organizer", "attendee", "member", "staff", "team",
    ),
    "Platform & Devices": (
        "web", "website", "mobile", "android", "ios", "app", "desktop",
        "tablet", "browser", "pwa", "responsive", "cross-platform",
    ),
    "Core Features": (
        "login", "signup", "register", "search", "filter", "book", "booking",
        "order", "cart", "checkout", "course", "quiz", "chat", "dashboard",
        "track", "tracking", "notification", "upload", "report", "analytics",
        "review", "rating", "calendar", "schedule", "manage", "listing",
        "catalog", "ticket", "qr", "certificate", "form", "brief",
    ),
    "Payments / Monetization": (
        "pay", "payment", "stripe", "razorpay", "subscription", "free",
        "paid", "pricing", "invoice", "refund", "commission", "fee", "checkout",
    ),
    "Security & Privacy": (
        "auth", "login", "role", "permission", "encrypt", "privacy", "gdpr",
        "hipaa", "password", "sso", "oauth", "secure", "otp", "token", "data",
    ),
    "Timeline / Budget": (
        "week", "month", "deadline", "launch", "mvp", "budget", "cost",
        "dollar", "usd", "inr", "rupee", "phase", "milestone", "hackathon",
        "day", "days",
    ),
    "Success Criteria": (
        "metric", "kpi", "goal", "success", "reduce", "increase", "target",
        "measure", "convert", "conversion", "retention", "users",
    ),
}

PRIORITY_ORDER: dict[PriorityLevel, int] = {"high": 0, "medium": 1, "low": 2}


def _normalize(text: str) -> str:
    """Lowercase, normalize quotes/dashes, collapse whitespace for reliable matching."""
    text = text.lower()
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def verify_evidence_quote(original_text: str, quote: str | None) -> bool:
    """Return True if the quoted snippet is genuinely grounded in original_text."""
    if not quote or len(quote.strip()) < 3:
        return False
    norm_source = _normalize(original_text)
    norm_quote = _normalize(quote)
    if not norm_quote:
        return False
    if norm_quote in norm_source:
        return True
    # Allow minor ellipsis splits ("foo ... bar") if every chunk appears in source
    if "..." in quote:
        parts = [_normalize(p) for p in quote.split("...") if len(_normalize(p)) >= 3]
        return bool(parts) and all(part in norm_source for part in parts)
    return False


def detect_ambiguity_flags(original_text: str) -> list[AmbiguityFlag]:
    """Deterministically detect vague or subjective terms in the client request."""
    flags: list[AmbiguityFlag] = []
    lower_text = original_text.lower()
    seen: set[str] = set()

    for term, suggestion in VAGUE_TERMS:
        pattern = r"\b" + re.escape(term) + r"\b"
        match = re.search(pattern, lower_text)
        if match and term not in seen:
            seen.add(term)
            start = max(0, match.start() - 28)
            end = min(len(original_text), match.end() + 28)
            excerpt = original_text[start:end].strip()
            if start > 0:
                excerpt = "..." + excerpt
            if end < len(original_text):
                excerpt = excerpt + "..."
            flags.append(AmbiguityFlag(term=term, excerpt=excerpt, suggestion=suggestion))
    return flags


def evaluate_dimension_coverage(original_text: str) -> list[DimensionCoverage]:
    """Check which standard project dimensions appear in the request text."""
    norm_text = _normalize(original_text)
    tokens = set(norm_text.split())
    coverage: list[DimensionCoverage] = []

    for dimension, keywords in DIMENSION_KEYWORDS.items():
        found = any(
            (kw in norm_text if " " in kw else kw in tokens) for kw in keywords
        )
        coverage.append(
            DimensionCoverage(
                dimension=dimension,
                covered=found,
                status="covered" if found else "missing",
            )
        )
    return coverage


def compute_clarity_score(
    dimension_coverage: list[DimensionCoverage],
    explicit_count: int,
    unclear_count: int,
    missing_count: int,
    ambiguity_count: int,
    answered_questions: int = 0,
    total_questions: int = 0,
    confirmed_items: int = 0,
) -> int:
    """Deterministic 0-100 clarity score reflecting grounding & resolved gaps."""
    if not dimension_coverage:
        base_coverage = 0.0
    else:
        base_coverage = sum(1 for d in dimension_coverage if d.covered) / len(
            dimension_coverage
        )

    score = 20.0 + (base_coverage * 35.0)
    score += min(explicit_count * 4.0, 16.0)
    score -= min(unclear_count * 3.5, 14.0)
    score -= min(missing_count * 2.5, 12.0)
    score -= min(ambiguity_count * 2.5, 10.0)

    if total_questions > 0:
        score += (answered_questions / total_questions) * 28.0
    score += min(confirmed_items * 2.0, 12.0)

    return max(5, min(98, round(score)))


def _dedupe_titles(items: Iterable[AnalyzedItem]) -> list[AnalyzedItem]:
    seen: set[str] = set()
    unique: list[AnalyzedItem] = []
    for item in items:
        key = _normalize(item.title)
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def validate_and_enrich_analysis(
    original_text: str,
    raw: RawAnalysisResponse,
    model_used: str,
) -> RequirementAnalysis:
    """
    Apply deterministic validation rules on top of structured LLM output:
    1. Verify evidence snippets for 'explicit' items; downgrade ungrounded items to 'inferred'.
    2. Run deterministic vague-term ambiguity detection.
    3. Compute project dimension coverage.
    4. Deduplicate items and sort clarification questions by priority.
    5. Compute deterministic clarity score.
    """
    explicit_items: list[AnalyzedItem] = []
    inferred_items: list[AnalyzedItem] = []
    unclear_items: list[AnalyzedItem] = []
    missing_items: list[AnalyzedItem] = []
    warnings: list[str] = []

    for idx, item in enumerate(raw.items, start=1):
        status = item.status
        verified = verify_evidence_quote(original_text, item.evidence_quote)
        validation_note = None
        review_state = "pending"

        # Crucial anti-hallucination guardrail from Proposal Section 6
        if status == "explicit":
            if verified:
                validation_note = "Evidence quote matched original request."
            else:
                status = "inferred"
                validation_note = (
                    "Downgraded from explicit to inferred: no verbatim evidence found in request."
                )
                warnings.append(
                    f'"{item.title}" lacked a verbatim quote from the request and was moved to Inferred Assumptions.'
                )
        elif status == "unclear":
            validation_note = (
                "Matched ambiguous phrase in request."
                if verified
                else "Flagged as needing clarification."
            )

        analyzed = AnalyzedItem(
            id=f"req-{idx}",
            title=item.title.strip(),
            detail=item.detail.strip(),
            category=(item.category or "General").strip(),
            status=status,
            evidence_quote=item.evidence_quote.strip() if item.evidence_quote else None,
            evidence_verified=verified,
            validation_note=validation_note,
            source="ai",
            review_state=review_state,
        )

        if status == "explicit":
            explicit_items.append(analyzed)
        elif status == "inferred":
            inferred_items.append(analyzed)
        elif status == "unclear":
            unclear_items.append(analyzed)
        else:
            missing_items.append(analyzed)

    # Merge deterministic ambiguity detections if not already mentioned
    ambiguity_flags = detect_ambiguity_flags(original_text)
    existing_unclear_text = " ".join(_normalize(i.title + " " + (i.evidence_quote or "")) for i in unclear_items)
    rule_idx = 1
    for flag in ambiguity_flags:
        if _normalize(flag.term) not in existing_unclear_text:
            unclear_items.append(
                AnalyzedItem(
                    id=f"rule-amb-{rule_idx}",
                    title=f'Vague term: "{flag.term}" needs measurable criteria',
                    detail=flag.suggestion,
                    category="Clarity",
                    status="unclear",
                    evidence_quote=flag.term,
                    evidence_verified=True,
                    validation_note="Detected by deterministic ambiguity rule.",
                    source="rule",
                    review_state="pending",
                )
            )
            rule_idx += 1

    # Check standard project dimensions deterministically
    dimension_coverage = evaluate_dimension_coverage(original_text)
    existing_missing_text = " ".join(_normalize(i.title + " " + i.category) for i in missing_items)
    for dim in dimension_coverage:
        if not dim.covered:
            dim_key = _normalize(dim.dimension.split("/")[0].strip())
            if dim_key not in existing_missing_text:
                missing_items.append(
                    AnalyzedItem(
                        id=f"rule-dim-{rule_idx}",
                        title=f"{dim.dimension} not specified",
                        detail="Not mentioned in the initial request. Confirm whether this applies to MVP scope.",
                        category=dim.dimension.split("/")[0].strip(),
                        status="missing",
                        evidence_quote=None,
                        evidence_verified=False,
                        validation_note="Detected by deterministic coverage rule.",
                        source="rule",
                        review_state="pending",
                    )
                )
                rule_idx += 1

    explicit_items = _dedupe_titles(explicit_items)
    inferred_items = _dedupe_titles(inferred_items)
    unclear_items = _dedupe_titles(unclear_items)
    missing_items = _dedupe_titles(missing_items)

    # Validate & sort clarification questions by priority
    questions: list[ClarificationQuestion] = []
    seen_q: set[str] = set()
    for idx, q in enumerate(raw.clarification_questions, start=1):
        norm_q = _normalize(q.question)
        if not norm_q or norm_q in seen_q:
            continue
        seen_q.add(norm_q)
        questions.append(
            ClarificationQuestion(
                id=f"q-{idx}",
                question=q.question.strip(),
                linked_gap=q.linked_gap.strip() or "Scope clarification",
                priority=q.priority,
                why_it_matters=q.why_it_matters.strip(),
                category=q.linked_gap.strip() or "Scope",
            )
        )

    questions.sort(key=lambda q: PRIORITY_ORDER.get(q.priority, 1))

    clarity_score = compute_clarity_score(
        dimension_coverage=dimension_coverage,
        explicit_count=len(explicit_items),
        unclear_count=len(unclear_items),
        missing_count=len(missing_items),
        ambiguity_count=len(ambiguity_flags),
    )

    return RequirementAnalysis(
        project_title=(raw.project_title or "Untitled Project").strip(),
        summary=(raw.summary or "").strip(),
        explicit_requirements=explicit_items,
        inferred_requirements=inferred_items,
        unclear_requirements=unclear_items,
        missing_requirements=missing_items,
        clarification_questions=questions,
        ambiguity_flags=ambiguity_flags,
        dimension_coverage=dimension_coverage,
        clarity_score=clarity_score,
        validation_warnings=warnings,
        model_used=model_used,
    )


def compute_post_refinement_score(
    idea: str,
    reviewed_items: list[ReviewedItemInput],
    questions: list[QuestionAnswerInput],
    initial_score: int = 0,
) -> int:
    """Recompute clarity score after human review & clarification answers."""
    combined_text = idea + " " + " ".join(q.answer for q in questions if q.answer.strip())
    coverage = evaluate_dimension_coverage(combined_text)
    ambiguities = detect_ambiguity_flags(idea)

    answered = sum(1 for q in questions if q.answer.strip() and not q.deferred)
    total_q = len(questions)
    confirmed = sum(
        1 for item in reviewed_items if item.review_state in ("confirmed", "edited")
    )
    unresolved_unclear = sum(
        1
        for item in reviewed_items
        if item.status == "unclear" and item.review_state == "pending"
    )
    unresolved_missing = sum(
        1
        for item in reviewed_items
        if item.status == "missing" and item.review_state == "pending"
    )

    score = compute_clarity_score(
        dimension_coverage=coverage,
        explicit_count=sum(
            1 for item in reviewed_items if item.status == "explicit" and item.review_state != "rejected"
        ),
        unclear_count=max(0, unresolved_unclear - answered // 2),
        missing_count=max(0, unresolved_missing - answered),
        ambiguity_count=max(0, len(ambiguities) - answered),
        answered_questions=answered,
        total_questions=total_q,
        confirmed_items=confirmed,
    )
    # Never artificially jump down if user answered questions
    if answered > 0 or confirmed > 0:
        score = max(score, min(98, initial_score + min(answered * 5, 25) + min(confirmed * 2, 10)))
    return score
