"""Exercise the local HTTP and MCP boundaries against the demo runtime."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from anyio import run
from fastapi.testclient import TestClient
from mcp.shared.memory import create_connected_server_and_client_session

from legal_gateway.api import create_app
from legal_gateway.mcp_server import create_server
from legal_gateway.runtime import build_runtime_service

DEMO_DOCUMENT_ID = "synthetic-demo-protection-contract-v1"
DEMO_DATE = "2026-08-15"


def _configure_local_qwen(model: str, timeout_seconds: int) -> None:
    """Set safe local defaults without writing provider settings to disk."""
    os.environ.setdefault("LEGAL_GATEWAY_LLM_BASE_URL", "http://localhost:11434/v1")
    os.environ.setdefault("LEGAL_GATEWAY_LLM_API_KEY", "ollama")
    os.environ.setdefault("LEGAL_GATEWAY_LLM_MODEL", model)
    os.environ.setdefault("LEGAL_GATEWAY_LLM_TIMEOUT_SECONDS", str(timeout_seconds))
    os.environ.setdefault("LEGAL_GATEWAY_LLM_MAX_TOKENS", "500")


def _review_body(requirement_text: str) -> dict[str, str]:
    """Build one bounded review request."""
    return {
        "document_id": DEMO_DOCUMENT_ID,
        "requirement_text": requirement_text,
        "jurisdiction": "SG",
        "as_of": DEMO_DATE,
    }


def _payload(result: Any) -> dict[str, Any]:
    """Read structured MCP output across SDK result variants."""
    structured = getattr(result, "structuredContent", None)
    if structured:
        return structured
    return json.loads(result.content[0].text)


def _run_http(service) -> dict[str, Any]:
    """Exercise health, supported/incomplete reviews, and HTTP refusal behavior."""
    client = TestClient(create_app(service, api_key="demo-secret"))
    health = client.get("/health")
    supported = client.post(
        "/review",
        json=_review_body("reasonable security arrangements to protect personal data"),
        headers={"X-API-Key": "demo-secret"},
    )
    incomplete = client.post(
        "/review",
        json=_review_body("lunar sample export permits"),
        headers={"X-API-Key": "demo-secret"},
    )
    uploaded = client.post(
        "/review-upload",
        json={
            "document_name": "smoke-upload.md",
            "document_text": (
                "The vendor must protect personal data using reasonable security arrangements "
                "appropriate to the information it handles."
            ),
            "requirement_text": "reasonable security arrangements to protect personal data",
            "jurisdiction": "SG",
            "as_of": DEMO_DATE,
        },
        headers={"X-API-Key": "demo-secret"},
    )
    evaluation = client.get("/evaluation", headers={"X-API-Key": "demo-secret"})
    unauthorized = client.post(
        "/review",
        json=_review_body("reasonable security arrangements to protect personal data"),
    )
    unknown_document = client.post(
        "/review",
        json={
            **_review_body("reasonable security arrangements to protect personal data"),
            "document_id": "not-allow-listed",
        },
        headers={"X-API-Key": "demo-secret"},
    )
    if (
        health.status_code != 200
        or supported.status_code != 200
        or incomplete.status_code != 200
        or uploaded.status_code != 200
        or evaluation.status_code != 200
    ):
        raise RuntimeError(
            "HTTP demo failed: "
            f"health={health.status_code}, supported={supported.status_code}, "
            f"incomplete={incomplete.status_code}, uploaded={uploaded.status_code}, "
            f"evaluation={evaluation.status_code}"
        )
    supported_payload = supported.json()
    incomplete_payload = incomplete.json()
    uploaded_payload = uploaded.json()
    evaluation_payload = evaluation.json()
    supported_findings = supported_payload["findings"]
    incomplete_findings = incomplete_payload["findings"]
    if not any(finding["status"] == "supported" for finding in supported_findings):
        raise RuntimeError("HTTP demo expected at least one supported finding")
    if any(finding["status"] == "supported" for finding in incomplete_findings):
        raise RuntimeError("HTTP demo found supported evidence for the unsupported case")
    if not supported_payload["authority_sources"]:
        raise RuntimeError("HTTP demo expected source provenance for supported evidence")
    if incomplete_payload["authority_passages"] or incomplete_payload["authority_sources"]:
        raise RuntimeError("HTTP demo found evidence for the incomplete case")
    if any(
        candidate["accepted_as_evidence"]
        for candidate in incomplete_payload["retrieval_candidates"]
    ):
        raise RuntimeError("HTTP demo accepted a retrieval candidate for the incomplete case")
    if uploaded_payload["request"]["document_name"] != "smoke-upload.md":
        raise RuntimeError("HTTP demo upload did not preserve the document name")
    if not uploaded_payload["request"]["document_id"].startswith("uploaded-"):
        raise RuntimeError("HTTP demo upload did not receive a temporary document ID")
    source_list = client.get("/sources", headers={"X-API-Key": "demo-secret"})
    if source_list.status_code != 200 or any(
        source["source_id"] == uploaded_payload["request"]["document_id"]
        for source in source_list.json()
    ):
        raise RuntimeError("HTTP demo upload was persisted in the source registry")
    if evaluation_payload["cases"] != 30 or not evaluation_payload["all_passed"]:
        raise RuntimeError("HTTP demo evaluation report did not pass all 30 cases")
    if unauthorized.status_code != 401 or unknown_document.status_code != 400:
        raise RuntimeError(
            "HTTP demo refusal checks failed: "
            f"unauthorized={unauthorized.status_code}, unknown={unknown_document.status_code}"
        )
    return {
        "health": health.json(),
        "supported_status": "supported",
        "supported_citations": [
            passage_id
            for finding in supported_findings
            for passage_id in finding["authority_passage_ids"]
        ],
        "incomplete_status": "incomplete",
        "incomplete_citations": [],
        "supported_source_count": len(supported_payload["authority_sources"]),
        "incomplete_candidate_count": len(incomplete_payload["retrieval_candidates"]),
        "uploaded_status": uploaded_payload["findings"][0]["status"]
        if uploaded_payload["findings"]
        else "no_obligations",
        "uploaded_persisted": False,
        "evaluation_cases": evaluation_payload["cases"],
        "evaluation_passed": evaluation_payload["passed"],
        "unauthorized_status": unauthorized.status_code,
        "unknown_document_status": unknown_document.status_code,
        "not_legal_advice": supported_payload["not_legal_advice"],
    }


async def _run_mcp_async(service) -> dict[str, Any]:
    """Exercise MCP search and an authority-scope refusal in-process."""
    async with create_connected_server_and_client_session(create_server(service)) as session:
        await session.initialize()
        search_result = await session.call_tool(
            "search_authorities",
            {
                "query": "personal data definition identifiable individual",
                "jurisdiction": "SG",
                "as_of": DEMO_DATE,
            },
        )
        refused_result = await session.call_tool(
            "search_authorities",
            {
                "query": "security incidents",
                "jurisdiction": "SG",
                "as_of": DEMO_DATE,
                "source_kinds": ["synthetic_contract"],
            },
        )
        if search_result.isError or not refused_result.isError:
            raise RuntimeError("MCP demo boundary check failed")
        search_payload = _payload(search_result)
        return {
            "search_first_passage": search_payload["results"][0]["passage_id"],
            "search_not_legal_advice": search_payload["not_legal_advice"],
            "authority_scope_refused": refused_result.isError,
        }


def run_smoke(
    database_path: Path,
    index_path: Path,
    model_cache_dir: Path,
    model: str = "qwen2.5:3b",
    timeout_seconds: int = 90,
) -> dict[str, Any]:
    """Run both local boundaries against one shared Qwen-backed service."""
    _configure_local_qwen(model, timeout_seconds)
    service = build_runtime_service(
        database_path,
        index_path,
        model_cache_dir,
        "openai-compatible",
    )
    return {
        "http": _run_http(service),
        "mcp": run(_run_mcp_async, service),
        "model": os.environ["LEGAL_GATEWAY_LLM_MODEL"],
    }
