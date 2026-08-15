"""Evidence-bounded obligation extraction, comparison, and explanation."""

import re
from datetime import datetime, timezone

from .llm import ModelClient
from .models import (
    Finding,
    FindingStatus,
    Obligation,
    Passage,
    ReviewRequest,
    ReviewResult,
    SourceKind,
)
from .search import hybrid_search, search_passages
from .semantic import ChromaSemanticIndex
from .sources import SourceStore

GENERIC_OBLIGATION_TERMS = {
    "and",
    "customer",
    "must",
    "organisation",
    "organization",
    "the",
    "vendor",
}


def _normalise_words(value: str) -> set[str]:
    """Return meaningful lowercase words for a conservative deterministic comparison."""
    return {
        word
        for word in re.findall(r"[a-z0-9]{3,}", value.lower())
        if word not in GENERIC_OBLIGATION_TERMS
    }


def _compare_obligation(obligation: Obligation, authority_passages: list[Passage]) -> Finding:
    """Compare obligation wording with retrieved evidence without making a legal conclusion."""
    action_terms = _normalise_words(obligation.action)
    object_terms = _normalise_words(obligation.object)
    matching_passages = [
        passage
        for passage in authority_passages
        if action_terms & _normalise_words(passage.text)
        and object_terms & _normalise_words(passage.text)
    ]
    if not matching_passages:
        return Finding(
            obligation_id=obligation.obligation_id,
            status=FindingStatus.INCOMPLETE,
            reason="No retrieved authority passage contains a matching obligation term.",
        )

    return Finding(
        obligation_id=obligation.obligation_id,
        status=FindingStatus.SUPPORTED,
        authority_passage_ids=[passage.passage_id for passage in matching_passages],
        reason=(
            "Retrieved authority evidence contains matching obligation terms; "
            "human review remains required."
        ),
    )


def _evidence_passages(
    findings: list[Finding],
    authority_passages: list[Passage],
) -> list[Passage]:
    """Keep only passages explicitly accepted as evidence by a deterministic finding."""
    evidence_ids = {
        passage_id
        for finding in findings
        for passage_id in finding.authority_passage_ids
    }
    return [passage for passage in authority_passages if passage.passage_id in evidence_ids]


def _incomplete_explanation() -> str:
    """Explain an evidence gap without asking a model to interpret unrelated candidates."""
    return (
        "No authority passage was accepted as evidence for the extracted obligation. "
        "The current evidence set is insufficient to validate this requirement. "
        "Human review remains required."
    )


def review_document(
    store: SourceStore,
    request: ReviewRequest,
    model: ModelClient,
    semantic_index: ChromaSemanticIndex | None = None,
) -> ReviewResult:
    """Run the two-call review workflow with deterministic evidence checks."""
    contract_passages = store.get_passages(request.document_id)
    if not contract_passages:
        raise ValueError("document_id is not an allow-listed source")
    if not store.source_is_allowed(request.document_id, request.jurisdiction, request.as_of):
        raise ValueError("document is outside the requested jurisdiction or effective date")

    source_kinds = (
        SourceKind.LEGISLATION,
        SourceKind.GUIDANCE,
        SourceKind.SYNTHETIC_POLICY,
    )
    if semantic_index is None:
        authority_passages = search_passages(
            store,
            query=request.requirement_text,
            jurisdiction=request.jurisdiction,
            as_of=request.as_of,
            source_kinds=source_kinds,
        )
    else:
        authority_passages = hybrid_search(
            store,
            semantic_index=semantic_index,
            query=request.requirement_text,
            jurisdiction=request.jurisdiction,
            as_of=request.as_of,
            source_kinds=source_kinds,
        )
    obligations = model.extract_obligations(contract_passages)
    contract_ids = {passage.passage_id for passage in contract_passages}
    if any(
        passage_id not in contract_ids
        for obligation in obligations
        for passage_id in obligation.source_passage_ids
    ):
        raise ValueError("extraction returned a citation outside the contract")

    findings = [_compare_obligation(obligation, authority_passages) for obligation in obligations]
    evidence_passages = _evidence_passages(findings, authority_passages)
    if evidence_passages:
        explanation = model.explain_review(obligations, findings, evidence_passages)
    else:
        explanation = _incomplete_explanation()
    if not explanation.strip():
        raise ValueError("explanation call returned empty output")

    return ReviewResult(
        request=request,
        obligations=obligations,
        findings=findings,
        authority_passages=evidence_passages,
        explanation=explanation,
        generated_at=datetime.now(timezone.utc),
    )
