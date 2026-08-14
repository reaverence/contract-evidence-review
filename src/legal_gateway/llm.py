"""Small model boundary used by the review workflow."""

from typing import Protocol

from .models import Finding, Obligation, Passage


class ModelClient(Protocol):
    """The two model operations required by the first workflow."""

    def extract_obligations(self, contract_passages: list[Passage]) -> list[Obligation]:
        """Extract candidate obligations from contract evidence."""

    def explain_review(
        self,
        obligations: list[Obligation],
        findings: list[Finding],
        authority_passages: list[Passage],
    ) -> str:
        """Explain validated findings using only supplied evidence."""


class FakeModelClient:
    """Deterministic model double for tests and local development."""

    def __init__(self, obligations: list[Obligation]) -> None:
        self.obligations = obligations
        self.extraction_calls = 0
        self.explanation_calls = 0

    def extract_obligations(self, contract_passages: list[Passage]) -> list[Obligation]:
        """Return configured obligations and record the extraction call."""
        self.extraction_calls += 1
        contract_ids = {passage.passage_id for passage in contract_passages}
        if any(
            passage_id not in contract_ids
            for obligation in self.obligations
            for passage_id in obligation.source_passage_ids
        ):
            raise ValueError("fake model returned a citation outside the contract")
        return self.obligations

    def explain_review(
        self,
        obligations: list[Obligation],
        findings: list[Finding],
        authority_passages: list[Passage],
    ) -> str:
        """Return a deterministic explanation for local tests."""
        self.explanation_calls += 1
        evidence_ids = ", ".join(passage.passage_id for passage in authority_passages)
        statuses = ", ".join(
            f"{finding.obligation_id}: {finding.status.value}" for finding in findings
        )
        return (
            f"Reviewed {len(obligations)} obligation(s). Findings: {statuses}. "
            f"Evidence: {evidence_ids}."
        )


class UnconfiguredModelClient:
    """Fail clearly until a real provider is deliberately configured."""

    def extract_obligations(self, contract_passages: list[Passage]) -> list[Obligation]:
        """Reject review execution without a configured model provider."""
        raise RuntimeError("LLM provider is not configured for this local MCP server")

    def explain_review(
        self,
        obligations: list[Obligation],
        findings: list[Finding],
        authority_passages: list[Passage],
    ) -> str:
        """Reject explanation execution without a configured model provider."""
        raise RuntimeError("LLM provider is not configured for this local MCP server")
