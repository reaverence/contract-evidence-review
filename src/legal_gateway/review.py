"""Evidence-bounded obligation extraction, comparison, and explanation."""

import re
from datetime import datetime, timezone

from .llm import ModelClient
from .models import (
    Finding,
    FindingStatus,
    Obligation,
    Passage,
    RetrievalCandidateAudit,
    ReviewRequest,
    ReviewResult,
    SourceDocument,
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
MAX_CONTRACT_EXTRACTION_PASSAGES = 12


def _normalise_words(value: str) -> set[str]:
    """Return meaningful lowercase words for a conservative deterministic comparison."""
    return {
        word
        for word in re.findall(r"[a-z0-9]{3,}", value.lower())
        if word not in GENERIC_OBLIGATION_TERMS
    }


def _obligation_matches_requirement(obligation: Obligation, requirement_text: str) -> bool:
    """Keep only model obligations sharing a meaningful term with the requested requirement."""
    requirement_terms = _normalise_words(requirement_text)
    obligation_terms = _normalise_words(f"{obligation.action} {obligation.object}")
    return bool(requirement_terms & obligation_terms)


def _select_contract_passages(
    contract_passages: list[Passage],
    requirement_text: str,
) -> list[Passage]:
    """Bound the extraction prompt to contract passages relevant to the requirement."""
    requirement_terms = _normalise_words(requirement_text)
    scored = [
        (
            len(requirement_terms & _normalise_words(passage.text)),
            passage_number,
            passage,
        )
        for passage_number, passage in enumerate(contract_passages)
    ]
    relevant = [item for item in scored if item[0] > 0]
    if not relevant:
        return contract_passages[:1]
    relevant.sort(key=lambda item: (-item[0], item[1]))
    selected_numbers = {item[1] for item in relevant[:MAX_CONTRACT_EXTRACTION_PASSAGES]}
    return [
        passage
        for passage_number, passage in enumerate(contract_passages)
        if passage_number in selected_numbers
    ]


def _compare_obligation(
    obligation: Obligation,
    authority_passages: list[Passage],
    requirement_text: str | None = None,
) -> Finding:
    """Compare obligation wording with retrieved evidence without making a legal conclusion."""
    if requirement_text is not None and not _obligation_matches_requirement(
        obligation,
        requirement_text,
    ):
        return Finding(
            obligation_id=obligation.obligation_id,
            status=FindingStatus.INCOMPLETE,
            reason=(
                "The extracted obligation has no meaningful action or object term in common "
                "with the requested requirement."
            ),
        )
    action_terms = _normalise_words(obligation.action)
    object_terms = _normalise_words(obligation.object)
    action_specific_terms = action_terms - object_terms
    if not action_specific_terms or not object_terms:
        return Finding(
            obligation_id=obligation.obligation_id,
            status=FindingStatus.INCOMPLETE,
            reason=(
                "The extracted obligation does not have enough distinct terms to compare safely."
            ),
        )
    matching_passages = [
        passage
        for passage in authority_passages
        if object_terms <= _normalise_words(passage.text)
        and action_specific_terms & _normalise_words(passage.text)
    ]
    if not matching_passages:
        return Finding(
            obligation_id=obligation.obligation_id,
            status=FindingStatus.INCOMPLETE,
            reason="No retrieved candidate matched both action and object terms.",
        )

    return Finding(
        obligation_id=obligation.obligation_id,
        status=FindingStatus.SUPPORTED,
        authority_passage_ids=[passage.passage_id for passage in matching_passages],
        reason=(
            "An in-scope candidate matched all object terms and an action-specific term; "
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


def _candidate_audits(
    findings: list[Finding],
    authority_candidates: list[Passage],
) -> list[RetrievalCandidateAudit]:
    """Explain which retrieved candidates did or did not become evidence."""
    evidence_ids = {
        passage_id
        for finding in findings
        for passage_id in finding.authority_passage_ids
    }
    return [
        RetrievalCandidateAudit(
            passage_id=passage.passage_id,
            source_id=passage.source_id,
            heading=passage.heading,
            locator=passage.locator,
            accepted_as_evidence=passage.passage_id in evidence_ids,
            reason=(
                "Accepted because it matched both action and object terms for an extracted "
                "obligation."
                if passage.passage_id in evidence_ids
                else "Retrieved candidate only; it did not match both action and object terms "
                "for an extracted obligation."
            ),
        )
        for passage in authority_candidates
    ]


def _authority_sources(
    store: SourceStore,
    evidence_passages: list[Passage],
) -> list[SourceDocument]:
    """Return unique source metadata for accepted evidence in stable passage order."""
    sources: list[SourceDocument] = []
    seen_ids: set[str] = set()
    for passage in evidence_passages:
        if passage.source_id in seen_ids:
            continue
        seen_ids.add(passage.source_id)
        try:
            sources.append(store.get_source(passage.source_id))
        except ValueError as error:
            raise ValueError("accepted evidence references an unknown source") from error
    return sources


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
        authority_candidates = search_passages(
            store,
            query=request.requirement_text,
            jurisdiction=request.jurisdiction,
            as_of=request.as_of,
            source_kinds=source_kinds,
        )
    else:
        authority_candidates = hybrid_search(
            store,
            semantic_index=semantic_index,
            query=request.requirement_text,
            jurisdiction=request.jurisdiction,
            as_of=request.as_of,
            source_kinds=source_kinds,
        )
    extraction_passages = _select_contract_passages(
        contract_passages,
        request.requirement_text,
    )
    obligations = model.extract_obligations(extraction_passages, request.requirement_text)
    contract_ids = {passage.passage_id for passage in contract_passages}
    if any(
        passage_id not in contract_ids
        for obligation in obligations
        for passage_id in obligation.source_passage_ids
    ):
        raise ValueError("extraction returned a citation outside the contract")

    findings = [
        _compare_obligation(obligation, authority_candidates, request.requirement_text)
        for obligation in obligations
    ]
    evidence_passages = _evidence_passages(findings, authority_candidates)
    candidate_audits = _candidate_audits(findings, authority_candidates)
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
        authority_sources=_authority_sources(store, evidence_passages),
        retrieval_candidates=candidate_audits,
        explanation=explanation,
        generated_at=datetime.now(timezone.utc),
    )
