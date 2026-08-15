"""Typed data contracts for the legal review workflow."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class SourceKind(StrEnum):
    """Kinds of sources allowed in the first workflow."""

    LEGISLATION = "legislation"
    GUIDANCE = "guidance"
    SYNTHETIC_CONTRACT = "synthetic_contract"
    SYNTHETIC_POLICY = "synthetic_policy"


class SourceDocument(BaseModel):
    """A versioned source record with provenance metadata."""

    model_config = ConfigDict(frozen=True)

    source_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    authority: str = Field(min_length=1)
    jurisdiction: str = Field(min_length=2, max_length=2)
    source_url: str | None = None
    source_kind: SourceKind
    version_label: str = Field(min_length=1)
    effective_from: date
    effective_to: date | None = None
    retrieved_at: datetime
    content_hash: str = Field(min_length=1)
    snapshot_sha256: str | None = None
    usage_note: str = Field(min_length=1)


class Passage(BaseModel):
    """A citeable passage belonging to one versioned source."""

    model_config = ConfigDict(frozen=True)

    passage_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    heading: str = Field(min_length=1)
    locator: str = Field(min_length=1)
    text: str = Field(min_length=1)
    text_hash: str = Field(min_length=1)


class Obligation(BaseModel):
    """A candidate obligation extracted from a contract passage."""

    model_config = ConfigDict(frozen=True)

    obligation_id: str = Field(min_length=1)
    subject: str = Field(min_length=1)
    action: str = Field(min_length=1)
    object: str = Field(min_length=1)
    condition: str | None = None
    deadline: str | None = None
    source_passage_ids: list[str] = Field(min_length=1)


class FindingStatus(StrEnum):
    """Conservative statuses for evidence comparison."""

    SUPPORTED = "supported"
    INCOMPLETE = "incomplete"
    AMBIGUOUS = "ambiguous"
    CONFLICTING = "conflicting"
    HUMAN_REVIEW_REQUIRED = "human_review_required"


class Finding(BaseModel):
    """A deterministic comparison between an obligation and authority evidence."""

    model_config = ConfigDict(frozen=True)

    obligation_id: str = Field(min_length=1)
    status: FindingStatus
    authority_passage_ids: list[str] = Field(default_factory=list)
    reason: str = Field(min_length=1)


class ReviewRequest(BaseModel):
    """Input for the first document-versus-requirement workflow."""

    document_id: str = Field(min_length=1, max_length=200)
    document_name: str | None = Field(default=None, max_length=200)
    requirement_text: str = Field(min_length=1, max_length=2000)
    jurisdiction: str = Field(min_length=2, max_length=2)
    as_of: date


class UploadedReviewRequest(BaseModel):
    """Bounded text from one temporary local document upload."""

    document_name: str = Field(min_length=1, max_length=200)
    document_text: str = Field(min_length=1, max_length=100_000)
    requirement_text: str = Field(min_length=1, max_length=2000)
    jurisdiction: str = Field(min_length=2, max_length=2)
    as_of: date


class AuthoritySearchRequest(BaseModel):
    """Bounded input for read-only authority retrieval."""

    query: str = Field(min_length=1, max_length=1000)
    jurisdiction: str = Field(min_length=2, max_length=2)
    as_of: date
    limit: int = Field(default=5, ge=1, le=20)
    source_kinds: list[SourceKind] | None = None


class SourceDetails(BaseModel):
    """Read-only source metadata and citeable passages for an allowed source."""

    source: SourceDocument
    passages: list[Passage]


class RetrievalCandidateAudit(BaseModel):
    """Metadata explaining whether a retrieved candidate became evidence."""

    model_config = ConfigDict(frozen=True)

    passage_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    heading: str = Field(min_length=1)
    locator: str = Field(min_length=1)
    accepted_as_evidence: bool
    reason: str = Field(min_length=1)


class ReviewResult(BaseModel):
    """The user-facing, evidence-linked review result."""

    request: ReviewRequest
    obligations: list[Obligation]
    findings: list[Finding]
    authority_passages: list[Passage]
    authority_sources: list[SourceDocument]
    retrieval_candidates: list[RetrievalCandidateAudit]
    explanation: str = Field(min_length=1)
    not_legal_advice: bool = True
    generated_at: datetime


class EvaluationCaseResult(BaseModel):
    """One deterministic evaluation case and its observed contract fields."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1)
    category: str = Field(min_length=1)
    operation: str = Field(min_length=1)
    passed: bool
    expected_status: str | None = None
    actual_status: str | None = None
    expected_authority_passage_ids: list[str] = Field(default_factory=list)
    actual_authority_passage_ids: list[str] = Field(default_factory=list)
    expected_passage_ids: list[str] = Field(default_factory=list)
    actual_passage_ids: list[str] = Field(default_factory=list)
    expected_error: bool = False
    error_type: str | None = None
    retrieval_candidate_count: int = Field(default=0, ge=0)
    accepted_evidence_count: int = Field(default=0, ge=0)
    authority_source_count: int = Field(default=0, ge=0)


class EvaluationCategorySummary(BaseModel):
    """Pass/fail counts for one evaluation category."""

    model_config = ConfigDict(frozen=True)

    category: str = Field(min_length=1)
    cases: int = Field(ge=0)
    passed: int = Field(ge=0)
    failed: int = Field(ge=0)


class EvaluationReport(BaseModel):
    """A deterministic regression report, not a legal-quality score."""

    model_config = ConfigDict(frozen=True)

    cases: int = Field(ge=1)
    passed: int = Field(ge=0)
    failed: int = Field(ge=0)
    pass_rate: float = Field(ge=0, le=1)
    all_passed: bool
    categories: list[EvaluationCategorySummary]
    results: list[EvaluationCaseResult] = Field(min_length=1)
    disclaimer: str = Field(min_length=1)
    generated_at: datetime
