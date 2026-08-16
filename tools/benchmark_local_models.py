"""Compare installed local chat models on the same bounded review cases."""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from typing import Any, Callable

from legal_gateway.models import ReviewRequest
from legal_gateway.runtime import build_runtime_service

DEFAULT_DATABASE = Path("data/runtime/demo/sources.sqlite3")
DEFAULT_INDEX = Path("data/runtime/demo/chroma")
DEFAULT_MODEL_CACHE = Path("data/runtime/pdpc-embedding-cache")
DEFAULT_MODELS = ("qwen2.5:3b", "qwen3:1.7b", "qwen3:4b", "phi4-mini:latest")
DEMO_DOCUMENT_ID = "synthetic-demo-protection-contract-v1"
SUPPORTED_REQUIREMENT = "reasonable security arrangements to protect personal data"
INCOMPLETE_REQUIREMENT = "lunar sample export permits"
DEMO_DATE = "2026-08-15"


def _timed(call: Callable[[], Any]) -> dict[str, Any]:
    """Run one benchmark call and retain a bounded result summary."""
    started = time.perf_counter()
    try:
        value = call()
    except Exception as error:  # noqa: BLE001 - a model failure belongs in the comparison
        return {
            "ok": False,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
            "error_type": type(error).__name__,
            "error": str(error),
        }
    return {
        "ok": True,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
        "value": value,
    }


def _request(requirement_text: str) -> ReviewRequest:
    """Build one identical request for every model."""
    return ReviewRequest(
        document_id=DEMO_DOCUMENT_ID,
        requirement_text=requirement_text,
        jurisdiction="SG",
        as_of=DEMO_DATE,
    )


def _review_summary(
    result: Any,
    expected_status: str,
    contract_passage_ids: set[str],
) -> dict[str, Any]:
    """Score only observable contract checks, not legal quality."""
    obligations = result.obligations
    contract_ids = {
        passage_id
        for obligation in obligations
        for passage_id in obligation.source_passage_ids
    }
    has_supported_finding = any(
        finding.status.value == "supported" for finding in result.findings
    )
    status = "supported" if has_supported_finding else "incomplete"
    return {
        "status": status,
        "expected_status": expected_status,
        "status_matches": status == expected_status,
        "first_finding_status": result.findings[0].status.value if result.findings else None,
        "obligation_count": len(obligations),
        "obligations_have_contract_citations": bool(obligations)
        and bool(contract_ids)
        and contract_ids.issubset(contract_passage_ids),
        "explanation_non_empty": bool(result.explanation.strip()),
        "not_legal_advice": result.not_legal_advice,
        "authority_passage_count": len(result.authority_passages),
    }


def benchmark_model(
    model: str,
    database_path: Path,
    index_path: Path,
    model_cache_dir: Path,
    timeout_seconds: int,
) -> dict[str, Any]:
    """Run the same supported and incomplete reviews against one local model."""
    os.environ["LEGAL_GATEWAY_LLM_BASE_URL"] = "http://localhost:11434/v1"
    os.environ["LEGAL_GATEWAY_LLM_API_KEY"] = "ollama"
    os.environ["LEGAL_GATEWAY_LLM_MODEL"] = model
    os.environ["LEGAL_GATEWAY_LLM_TIMEOUT_SECONDS"] = str(timeout_seconds)
    os.environ["LEGAL_GATEWAY_LLM_MAX_TOKENS"] = "500"

    service = build_runtime_service(
        database_path,
        index_path,
        model_cache_dir,
        "openai-compatible",
    )
    contract_passage_ids = {
        passage.passage_id for passage in service.store.get_passages(DEMO_DOCUMENT_ID)
    }
    cases = (
        ("supported", SUPPORTED_REQUIREMENT, "supported"),
        ("incomplete", INCOMPLETE_REQUIREMENT, "incomplete"),
    )
    results: dict[str, Any] = {}
    try:
        for case_id, requirement_text, expected_status in cases:
            measured = _timed(lambda: service.review(_request(requirement_text)))
            if measured["ok"]:
                results[case_id] = {
                    "elapsed_ms": measured["elapsed_ms"],
                    "checks": _review_summary(
                        measured["value"],
                        expected_status,
                        contract_passage_ids,
                    ),
                }
            else:
                results[case_id] = {key: value for key, value in measured.items() if key != "value"}
    finally:
        close = getattr(service.model, "close", None)
        if close is not None:
            close()
        service.store.connection.close()
    successful_cases = [
        result for result in results.values() if result.get("checks", {}).get("status_matches")
    ]
    return {
        "model": model,
        "cases": results,
        "all_contract_checks_passed": len(successful_cases) == len(cases)
        and all(
            result["checks"]["obligations_have_contract_citations"]
            and result["checks"]["explanation_non_empty"]
            and result["checks"]["not_legal_advice"]
            for result in successful_cases
        ),
    }


def main() -> int:
    """Run the local model comparison and print JSON results."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    parser.add_argument("--model-cache-dir", type=Path, default=DEFAULT_MODEL_CACHE)
    parser.add_argument("--timeout-seconds", type=int, default=120)
    parser.add_argument("--models", nargs="+", default=list(DEFAULT_MODELS))
    args = parser.parse_args()

    results = [
        benchmark_model(
            model,
            args.database,
            args.index,
            args.model_cache_dir,
            args.timeout_seconds,
        )
        for model in args.models
    ]
    print(
        json.dumps(
            {
                "database": str(args.database),
                "models": results,
                "selection_note": (
                    "This small benchmark measures contract behavior and latency only; "
                    "it does not establish legal quality or justify changing the default model."
                ),
            },
            indent=2,
        )
    )
    return 0 if all(result["all_contract_checks_passed"] for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
