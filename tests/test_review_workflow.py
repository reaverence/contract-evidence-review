import hashlib
import sqlite3
from datetime import date, datetime, timezone

import pytest

from legal_gateway.llm import FakeModelClient
from legal_gateway.models import (
    FindingStatus,
    Obligation,
    Passage,
    ReviewRequest,
    SourceDocument,
    SourceKind,
    UploadedReviewRequest,
)
from legal_gateway.review import (
    _compare_obligation,
    _obligation_matches_requirement,
    _select_contract_passages,
)
from legal_gateway.search import search_passages
from legal_gateway.service import ReviewService
from legal_gateway.sources import SourceStore


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _source(source_id: str, kind: SourceKind, title: str) -> SourceDocument:
    return SourceDocument(
        source_id=source_id,
        title=title,
        authority="Synthetic authority",
        jurisdiction="SG",
        source_kind=kind,
        version_label="v1",
        effective_from=date(2026, 1, 1),
        retrieved_at=datetime(2026, 8, 14, tzinfo=timezone.utc),
        content_hash=_hash(source_id),
        usage_note="Synthetic fixture for automated tests.",
    )


def _passage(passage_id: str, source_id: str, locator: str, text: str) -> Passage:
    return Passage(
        passage_id=passage_id,
        source_id=source_id,
        heading="Synthetic section",
        locator=locator,
        text=text,
        text_hash=_hash(text),
    )


class CandidateIndex:
    """Return controlled semantic candidates for review-boundary tests."""

    def __init__(self, candidates: list[Passage]) -> None:
        self.candidates = candidates

    def search(self, **_kwargs: object) -> list[Passage]:
        """Return candidates without deciding whether they are evidence."""
        return self.candidates


@pytest.fixture
def store() -> SourceStore:
    source_store = SourceStore(sqlite3.connect(":memory:"))
    contract = _source("contract-1", SourceKind.SYNTHETIC_CONTRACT, "Synthetic vendor contract")
    contract_passage = _passage(
        "contract-1-p1",
        contract.source_id,
        "8.2",
        "The vendor must report security incidents to the customer.",
    )
    authority = _source("authority-1", SourceKind.LEGISLATION, "Synthetic authority requirement")
    authority_passage = _passage(
        "authority-1-p1",
        authority.source_id,
        "4",
        "A vendor must report security incidents to the responsible organization.",
    )
    irrelevant_passage = _passage(
        "authority-1-p2",
        authority.source_id,
        "9",
        "A vendor may transfer personal data under certification rules.",
    )
    source_store.add_source(contract, [contract_passage])
    source_store.add_source(authority, [authority_passage, irrelevant_passage])
    return source_store


def test_search_applies_jurisdiction_and_date_filters(store: SourceStore) -> None:
    results = search_passages(
        store,
        "report security incidents",
        jurisdiction="SG",
        as_of=date(2026, 8, 14),
        source_kinds=(SourceKind.LEGISLATION,),
    )

    assert [passage.passage_id for passage in results] == ["authority-1-p1"]


def test_review_uses_two_model_operations_and_returns_citations(store: SourceStore) -> None:
    obligation = Obligation(
        obligation_id="obligation-1",
        subject="vendor",
        action="report",
        object="security incidents",
        source_passage_ids=["contract-1-p1"],
    )
    model = FakeModelClient([obligation])
    service = ReviewService(store, model)

    result = service.review(
        ReviewRequest(
            document_id="contract-1",
            requirement_text="report security incidents",
            jurisdiction="SG",
            as_of=date(2026, 8, 14),
        )
    )

    assert model.extraction_calls == 1
    assert model.explanation_calls == 1
    assert result.not_legal_advice is True
    assert result.findings[0].authority_passage_ids == ["authority-1-p1"]
    assert [passage.passage_id for passage in result.authority_passages] == ["authority-1-p1"]
    assert [source.source_id for source in result.authority_sources] == ["authority-1"]
    assert [candidate.passage_id for candidate in result.retrieval_candidates] == [
        "authority-1-p1"
    ]
    assert result.retrieval_candidates[0].accepted_as_evidence is True


def test_review_does_not_explain_or_return_unmatched_semantic_candidates(
    store: SourceStore,
) -> None:
    obligation = Obligation(
        obligation_id="obligation-lunar-export",
        subject="vendor",
        action="permit",
        object="lunar sample exports",
        source_passage_ids=["contract-1-p1"],
    )
    irrelevant_candidate = store.get_passages("authority-1")[1]
    model = FakeModelClient([obligation])
    service = ReviewService(
        store,
        model,
        semantic_index=CandidateIndex([irrelevant_candidate]),
    )

    result = service.review(
        ReviewRequest(
            document_id="contract-1",
            requirement_text="lunar sample export permits",
            jurisdiction="SG",
            as_of=date(2026, 8, 14),
        )
    )

    assert result.findings[0].status is FindingStatus.INCOMPLETE
    assert result.findings[0].authority_passage_ids == []
    assert result.authority_passages == []
    assert result.authority_sources == []
    assert [candidate.passage_id for candidate in result.retrieval_candidates] == [
        "authority-1-p2"
    ]
    assert result.retrieval_candidates[0].accepted_as_evidence is False
    assert "did not match" in result.retrieval_candidates[0].reason
    assert model.explanation_calls == 0
    assert "insufficient" in result.explanation.lower()
    assert "certification" not in result.explanation.lower()


def test_review_rejects_wrong_jurisdiction(store: SourceStore) -> None:
    model = FakeModelClient([])

    with pytest.raises(ValueError, match="jurisdiction"):
        ReviewService(store, model).review(
            ReviewRequest(
                document_id="contract-1",
                requirement_text="report security incidents",
                jurisdiction="PH",
                as_of=date(2026, 8, 14),
            )
        )


def test_uploaded_review_is_ephemeral_and_not_authority(store: SourceStore) -> None:
    uploaded_text = "The vendor must report security incidents to the customer."
    source_id = f"uploaded-{_hash(uploaded_text)[:24]}"
    obligation = Obligation(
        obligation_id="uploaded-obligation",
        subject="vendor",
        action="report",
        object="security incidents",
        source_passage_ids=[f"{source_id}-p1-1"],
    )
    service = ReviewService(store, FakeModelClient([obligation]))
    original_source_ids = {source.source_id for source in store.list_sources()}

    result = service.review_uploaded(
        UploadedReviewRequest(
            document_name="my-contract.md",
            document_text=uploaded_text,
            requirement_text="report security incidents",
            jurisdiction="SG",
            as_of=date(2026, 8, 14),
        )
    )

    assert result.request.document_name == "my-contract.md"
    assert result.findings[0].status is FindingStatus.SUPPORTED
    assert result.authority_sources[0].source_id == "authority-1"
    assert result.request.document_id == source_id
    assert {source.source_id for source in store.list_sources()} == original_source_ids


def test_uploaded_review_rejects_paths_and_unsupported_types(store: SourceStore) -> None:
    service = ReviewService(store, FakeModelClient([]))
    base_request = {
        "document_text": "A short document.",
        "requirement_text": "report security incidents",
        "jurisdiction": "SG",
        "as_of": date(2026, 8, 14),
    }

    with pytest.raises(ValueError, match="path"):
        service.review_uploaded(
            UploadedReviewRequest(document_name="folder\\contract.md", **base_request)
        )
    with pytest.raises(ValueError, match="only .md and .txt"):
        service.review_uploaded(
            UploadedReviewRequest(document_name="contract.pdf", **base_request)
        )


def test_comparison_does_not_support_from_generic_terms_only() -> None:
    obligation = Obligation(
        obligation_id="obligation-records",
        subject="vendor",
        action="keep service records",
        object="customer",
        source_passage_ids=["contract-1-p1"],
    )
    authority = _passage(
        "authority-generic-p1",
        "authority-generic",
        "1",
        "The organisation and customer are responsible for protecting personal data.",
    )

    finding = _compare_obligation(obligation, [authority])

    assert finding.status is FindingStatus.INCOMPLETE
    assert finding.authority_passage_ids == []


def test_requirement_gate_rejects_unrelated_model_obligation() -> None:
    obligation = Obligation(
        obligation_id="obligation-process-data",
        subject="vendor",
        action="process",
        object="personal data",
        source_passage_ids=["contract-1-p1"],
    )

    assert not _obligation_matches_requirement(obligation, "lunar sample export permits")


def test_contract_extraction_selection_is_bounded_and_keeps_source_order() -> None:
    passages = [
        _passage(f"contract-p{number}", "contract-1", str(number), text)
        for number, text in enumerate(
            [
                "The parties sign this fictional agreement.",
                "The vendor must protect personal data using reasonable safeguards.",
                "The vendor must retain personal data for the service term.",
            ],
            start=1,
        )
    ]

    selected = _select_contract_passages(passages, "protect personal data")

    assert [passage.passage_id for passage in selected] == ["contract-p2", "contract-p3"]


def test_comparison_requires_all_object_terms_and_an_action_specific_term() -> None:
    obligation = Obligation(
        obligation_id="obligation-report-incidents",
        subject="vendor",
        action="report",
        object="security incidents",
        source_passage_ids=["contract-1-p1"],
    )
    authority = _passage(
        "authority-security-p1",
        "authority-security",
        "1",
        "The organisation must protect personal data using reasonable security arrangements.",
    )

    finding = _compare_obligation(obligation, [authority])

    assert finding.status is FindingStatus.INCOMPLETE
    assert finding.authority_passage_ids == []
