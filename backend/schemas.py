from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


RequirementStatus = Literal["explicit", "inferred", "unclear", "missing"]
ReviewState = Literal["pending", "confirmed", "rejected", "edited"]
PriorityLevel = Literal["high", "medium", "low"]


# ── AI structured extraction schemas (passed to Gemini) ─────────────────────


class RawExtractedItem(BaseModel):
    title: str = Field(
        description="Short, clear requirement or gap statement (max ~15 words)."
    )
    detail: str = Field(
        default="",
        description="Concise explanation of what this means or what is unclear/missing.",
    )
    category: str = Field(
        default="General",
        description="Dimension such as Goal, Feature, User Role, Platform, Payment, Integration, Security, Performance, Timeline, Budget, or Scope.",
    )
    status: RequirementStatus = Field(
        description="Must be one of: explicit, inferred, unclear, missing."
    )
    evidence_quote: str = Field(
        default="",
        description="Exact short verbatim substring copied from the user's request supporting an explicit or unclear item. Empty string if inferred or missing.",
    )

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, value):
        cleaned = str(value or "inferred").strip().lower()
        return cleaned if cleaned in ("explicit", "inferred", "unclear", "missing") else "inferred"

    @field_validator("evidence_quote", mode="before")
    @classmethod
    def coerce_quote(cls, value):
        return "" if value is None else str(value)


class RawClarificationQuestion(BaseModel):
    question: str = Field(
        description="Concise, specific question resolving a detected ambiguity or missing detail."
    )
    linked_gap: str = Field(
        default="Scope",
        description="Exact short label of the unclear or missing requirement/dimension this question resolves.",
    )
    priority: PriorityLevel = Field(
        default="medium",
        description="high if it impacts scope, architecture, cost, or core workflow; medium if important for usability/delivery; low if polish or nice-to-have.",
    )
    why_it_matters: str = Field(
        default="",
        description="One short sentence explaining how the answer impacts scope, cost, architecture, or delivery risk.",
    )

    @field_validator("priority", mode="before")
    @classmethod
    def normalize_priority(cls, value):
        cleaned = str(value or "medium").strip().lower()
        return cleaned if cleaned in ("high", "medium", "low") else "medium"


class RawAnalysisResponse(BaseModel):
    project_title: str = Field(
        description="Short descriptive title inferred from the request (3 to 7 words)."
    )
    summary: str = Field(
        description="Neutral 1 to 2 sentence summary using ONLY stated facts without adding unrequested features."
    )
    items: list[RawExtractedItem] = Field(
        default_factory=list,
        description="All extracted requirements separated into explicit, inferred, unclear, and missing.",
    )
    clarification_questions: list[RawClarificationQuestion] = Field(
        default_factory=list,
        description="4 to 8 prioritized clarification questions tied to unclear/missing items.",
    )


class RawProjectBrief(BaseModel):
    project_title: str = Field(description="Concise project title.")
    executive_overview: str = Field(
        description="Clear overview reflecting ONLY confirmed request facts and user answers."
    )
    objectives: list[str] = Field(
        default_factory=list,
        description="Concrete project objectives grounded in confirmed facts and answers.",
    )
    target_users: list[str] = Field(
        default_factory=list,
        description="Confirmed user groups/roles. Say 'Not yet confirmed' if unknown.",
    )
    in_scope: list[str] = Field(
        default_factory=list,
        description="Confirmed features and deliverables strictly in scope.",
    )
    out_of_scope: list[str] = Field(
        default_factory=list,
        description="Items explicitly excluded, rejected by the reviewer, or deferred.",
    )
    confirmed_functional_requirements: list[str] = Field(
        default_factory=list,
        description="Actionable functional requirements confirmed by original text, reviewer, or user answers.",
    )
    non_functional_considerations: list[str] = Field(
        default_factory=list,
        description="Performance, security, reliability, accessibility, or platform expectations.",
    )
    constraints: list[str] = Field(
        default_factory=list,
        description="Confirmed budget, timeline, compliance, platform, or technical constraints.",
    )
    assumptions_requiring_approval: list[str] = Field(
        default_factory=list,
        description="Any inferred assumptions NOT yet explicitly approved by the client.",
    )
    unresolved_questions: list[str] = Field(
        default_factory=list,
        description="Questions that remained unanswered or marked 'Decide later'.",
    )
    suggested_tech_direction: list[str] = Field(
        default_factory=list,
        description="Optional AI suggestions for architecture or stack, clearly prefaced as suggestions.",
    )
    expected_outcomes: list[str] = Field(
        default_factory=list,
        description="Measurable success indicators or expected outcomes.",
    )


# ── API request / response models ───────────────────────────────────────────


class ProjectRequest(BaseModel):
    idea: str = Field(min_length=10, max_length=6000)

    @field_validator("idea")
    @classmethod
    def strip_and_validate(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise ValueError("Please enter at least 10 characters describing your project.")
        return cleaned


class AnalyzedItem(BaseModel):
    id: str
    title: str
    detail: str = ""
    category: str = "General"
    status: RequirementStatus
    evidence_quote: Optional[str] = None
    evidence_verified: bool = False
    validation_note: Optional[str] = None
    source: Literal["ai", "rule", "user"] = "ai"
    review_state: ReviewState = "pending"


class ClarificationQuestion(BaseModel):
    id: str
    question: str
    linked_gap: str
    priority: PriorityLevel
    why_it_matters: str
    category: str = "Scope"
    answer: str = ""
    deferred: bool = False


class AmbiguityFlag(BaseModel):
    term: str
    excerpt: str
    suggestion: str


class DimensionCoverage(BaseModel):
    dimension: str
    covered: bool
    status: Literal["covered", "missing"]


class RequirementAnalysis(BaseModel):
    project_title: str
    summary: str
    explicit_requirements: list[AnalyzedItem]
    inferred_requirements: list[AnalyzedItem]
    unclear_requirements: list[AnalyzedItem]
    missing_requirements: list[AnalyzedItem]
    clarification_questions: list[ClarificationQuestion]
    ambiguity_flags: list[AmbiguityFlag]
    dimension_coverage: list[DimensionCoverage]
    clarity_score: int = Field(ge=0, le=100)
    validation_warnings: list[str] = Field(default_factory=list)
    model_used: str = ""


class QuestionAnswerInput(BaseModel):
    id: str
    question: str
    linked_gap: str = ""
    priority: PriorityLevel = "medium"
    answer: str = ""
    deferred: bool = False


class ReviewedItemInput(BaseModel):
    id: str
    title: str
    detail: str = ""
    category: str = "General"
    status: RequirementStatus
    evidence_quote: Optional[str] = None
    review_state: ReviewState = "pending"


class RefineRequest(BaseModel):
    idea: str = Field(min_length=10, max_length=6000)
    project_title: str = ""
    initial_clarity_score: int = Field(default=0, ge=0, le=100)
    reviewed_items: list[ReviewedItemInput] = Field(default_factory=list)
    questions: list[QuestionAnswerInput] = Field(default_factory=list)
    # Backwards-compatible field if a simple client posts {"idea": ..., "answers": {...}}
    answers: dict[str, str] = Field(default_factory=dict)


class DecisionLogEntry(BaseModel):
    action: str
    item: str
    note: str = ""


class RefinedBriefResponse(BaseModel):
    status_label: str = "DRAFT — Pending Human Approval"
    project_title: str
    executive_overview: str
    objectives: list[str]
    target_users: list[str]
    in_scope: list[str]
    out_of_scope: list[str]
    confirmed_functional_requirements: list[str]
    non_functional_considerations: list[str]
    constraints: list[str]
    assumptions_requiring_approval: list[str]
    unresolved_questions: list[str]
    suggested_tech_direction: list[str]
    expected_outcomes: list[str]
    decision_history: list[DecisionLogEntry]
    clarity_score_before: int
    clarity_score_after: int
    refined_brief_markdown: str
    generated_at: str
    model_used: str = ""
