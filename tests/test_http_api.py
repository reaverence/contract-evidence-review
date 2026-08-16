import hashlib
import sqlite3
from datetime import date, datetime, timezone

from fastapi.testclient import TestClient

from legal_gateway.api import create_app
from legal_gateway.llm import FakeModelClient
from legal_gateway.models import Obligation, Passage, SourceDocument, SourceKind
from legal_gateway.service import ReviewService
from legal_gateway.sources import SourceStore


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def test_http_api_protects_routes_and_uses_shared_service() -> None:
    store = SourceStore(sqlite3.connect(":memory:", check_same_thread=False))
    contract = SourceDocument(
        source_id="contract-http",
        title="Synthetic HTTP contract",
        authority="Synthetic authority",
        jurisdiction="SG",
        source_kind=SourceKind.SYNTHETIC_CONTRACT,
        version_label="v1",
        effective_from=date(2026, 1, 1),
        retrieved_at=datetime(2026, 8, 15, tzinfo=timezone.utc),
        content_hash=_hash("contract-http"),
        usage_note="Synthetic HTTP test fixture.",
    )
    contract_passage = Passage(
        passage_id="contract-http-p1",
        source_id=contract.source_id,
        heading="Reporting",
        locator="8.2",
        text="The vendor must report security incidents to the customer.",
        text_hash=_hash("contract-http-p1"),
    )
    authority = contract.model_copy(
        update={
            "source_id": "authority-http",
            "title": "Synthetic HTTP authority",
            "source_kind": SourceKind.LEGISLATION,
            "content_hash": _hash("authority-http"),
        }
    )
    authority_passage = contract_passage.model_copy(
        update={
            "passage_id": "authority-http-p1",
            "source_id": authority.source_id,
            "locator": "4",
            "text": "A vendor must report security incidents to the responsible organization.",
            "text_hash": _hash("authority-http-p1"),
        }
    )
    store.add_source(contract, [contract_passage])
    store.add_source(authority, [authority_passage])
    obligation = Obligation(
        obligation_id="obligation-http",
        subject="vendor",
        action="report",
        object="security incidents",
        source_passage_ids=[contract_passage.passage_id],
    )
    service = ReviewService(store, FakeModelClient([obligation]))
    client = TestClient(create_app(service, api_key="demo-secret"))

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    evaluation_unauthorized = client.get("/evaluation")
    assert evaluation_unauthorized.status_code == 401
    evaluation = client.get("/evaluation", headers={"X-API-Key": "demo-secret"})
    assert evaluation.status_code == 200
    assert evaluation.json()["cases"] == 30
    assert evaluation.json()["all_passed"] is True
    assert evaluation.json()["pass_rate"] == 1.0

    home = client.get("/", follow_redirects=False)
    assert home.status_code == 307
    assert home.headers["location"] == "/ui/"
    ui = client.get("/ui/")
    assert ui.status_code == 200
    assert "Evidence Review Gateway" in ui.text
    assert "Regression dashboard" in ui.text
    assert "Each numbered citation" in ui.text
    assert "retrieved passage chunks" in ui.text

    request = {
        "document_id": "contract-http",
        "requirement_text": "report security incidents",
        "jurisdiction": "SG",
        "as_of": "2026-08-15",
    }
    assert client.post("/review", json=request).status_code == 401

    review = client.post("/review", json=request, headers={"X-API-Key": "demo-secret"})
    assert review.status_code == 200
    assert review.json()["not_legal_advice"] is True
    assert review.json()["authority_sources"][0]["source_id"] == "authority-http"
    assert review.json()["retrieval_candidates"][0]["accepted_as_evidence"] is True
    assert "text" not in review.json()["retrieval_candidates"][0]

    uploaded_text = "The vendor must report security incidents to the customer."
    uploaded_source_id = f"uploaded-{_hash(uploaded_text)[:24]}"
    uploaded_obligation = Obligation(
        obligation_id="uploaded-obligation",
        subject="vendor",
        action="report",
        object="security incidents",
        source_passage_ids=[f"{uploaded_source_id}-p1-1"],
    )
    upload_service = ReviewService(store, FakeModelClient([uploaded_obligation]))
    upload_client = TestClient(create_app(upload_service, api_key="demo-secret"))
    upload_request = {
        "document_name": "uploaded-contract.txt",
        "document_text": uploaded_text,
        "requirement_text": "report security incidents",
        "jurisdiction": "SG",
        "as_of": "2026-08-15",
    }
    assert upload_client.post("/review-upload", json=upload_request).status_code == 401
    uploaded_review = upload_client.post(
        "/review-upload",
        json=upload_request,
        headers={"X-API-Key": "demo-secret"},
    )
    assert uploaded_review.status_code == 200
    assert uploaded_review.json()["request"]["document_name"] == "uploaded-contract.txt"
    assert uploaded_review.json()["findings"][0]["status"] == "supported"
    assert {item["source_id"] for item in upload_client.get(
        "/sources", headers={"X-API-Key": "demo-secret"}
    ).json()} == {"authority-http", "contract-http"}

    source = client.get("/sources/authority-http", headers={"X-API-Key": "demo-secret"})
    assert source.status_code == 200
    assert source.json()["source"]["source_id"] == "authority-http"
    assert source.json()["passages"][0]["locator"] == "4"

    source_list = client.get("/sources", headers={"X-API-Key": "demo-secret"})
    assert source_list.status_code == 200
    assert {item["source_id"] for item in source_list.json()} == {
        "authority-http",
        "contract-http",
    }
    assert client.get("/sources").status_code == 401

    missing = client.get("/sources/not-allow-listed", headers={"X-API-Key": "demo-secret"})
    assert missing.status_code == 404
