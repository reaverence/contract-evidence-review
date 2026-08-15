"""Thin read-only HTTP boundary for the legal review service."""

from __future__ import annotations

import argparse
import os
import secrets
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from .evaluation import build_evaluation_report
from .models import (
    EvaluationReport,
    ReviewRequest,
    ReviewResult,
    SourceDetails,
    SourceDocument,
    UploadedReviewRequest,
)
from .runtime import build_runtime_service
from .service import ReviewService

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
WEB_DIR = Path(__file__).resolve().parents[2] / "web"
DEFAULT_EVALUATION_CASES = (
    Path(__file__).resolve().parents[2] / "data" / "evaluation" / "cases.json"
)


def _api_key_dependency(api_key: str | None):
    """Create a small dependency that protects network-facing endpoints."""
    if api_key == "":
        raise ValueError("api_key must not be empty")

    def require_api_key(
        provided_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
    ) -> None:
        if api_key is not None and not secrets.compare_digest(provided_key or "", api_key):
            raise HTTPException(
                status_code=401,
                detail="invalid or missing API key",
                headers={"WWW-Authenticate": "ApiKey"},
            )

    return require_api_key


def create_app(
    service: ReviewService,
    api_key: str | None = None,
    evaluation_cases_path: Path | None = None,
) -> FastAPI:
    """Create the HTTP app around an already-configured service."""
    require_api_key = _api_key_dependency(api_key)
    cases_path = evaluation_cases_path or DEFAULT_EVALUATION_CASES
    app = FastAPI(
        title="Legal Evidence Obligations Gateway",
        version="0.1.0",
        description="Read-only evidence retrieval and review; not legal advice.",
    )
    app.mount("/ui", StaticFiles(directory=WEB_DIR, html=True), name="ui")

    @app.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        """Open the local browser client without exposing source data."""
        return RedirectResponse(url="/ui/")

    @app.get("/health")
    def health() -> dict[str, object]:
        """Return a minimal process health response without source content."""
        return {"status": "ok", "service": "legal-evidence-obligations-gateway"}

    @app.get(
        "/evaluation",
        response_model=EvaluationReport,
        dependencies=[Depends(require_api_key)],
    )
    def evaluation() -> EvaluationReport:
        """Return the deterministic synthetic regression report."""
        try:
            return build_evaluation_report(cases_path)
        except (OSError, ValueError, KeyError) as error:
            raise HTTPException(status_code=500, detail="evaluation report unavailable") from error

    @app.post("/review", response_model=ReviewResult, dependencies=[Depends(require_api_key)])
    def review(request: ReviewRequest) -> ReviewResult:
        """Run the shared review workflow without changing stored data."""
        try:
            return service.review(request)
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail="invalid review scope or document",
            ) from error
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail="review provider is unavailable") from error

    @app.post(
        "/review-upload",
        response_model=ReviewResult,
        dependencies=[Depends(require_api_key)],
    )
    def review_upload(request: UploadedReviewRequest) -> ReviewResult:
        """Review bounded text without persisting or indexing the uploaded document."""
        try:
            return service.review_uploaded(request)
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail="invalid uploaded document or scope",
            ) from error
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail="review provider is unavailable") from error

    @app.get(
        "/sources",
        response_model=list[SourceDocument],
        dependencies=[Depends(require_api_key)],
    )
    def source_list() -> list[SourceDocument]:
        """Return metadata for the allow-listed source selector."""
        return service.store.list_sources()

    @app.get(
        "/sources/{source_id}",
        response_model=SourceDetails,
        dependencies=[Depends(require_api_key)],
    )
    def source_details(source_id: str) -> SourceDetails:
        """Return metadata and passages for one allow-listed source."""
        if len(source_id) > 200:
            raise HTTPException(status_code=404, detail="source not found")
        try:
            return SourceDetails(
                source=service.store.get_source(source_id),
                passages=service.store.get_passages(source_id),
            )
        except ValueError as error:
            raise HTTPException(status_code=404, detail="source not found") from error

    return app


def _build_parser() -> argparse.ArgumentParser:
    """Build the local HTTP server parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--index-dir", type=Path)
    parser.add_argument("--model-cache-dir", type=Path)
    parser.add_argument("--llm-provider", default=None)
    parser.add_argument("--host", default=os.environ.get("LEGAL_GATEWAY_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--api-key", default=os.environ.get("LEGAL_GATEWAY_API_KEY"))
    return parser


def main() -> int:
    """Run the local HTTP server with a network-exposure guard."""
    args = _build_parser().parse_args()
    if args.host not in LOCAL_HOSTS and not args.api_key:
        raise SystemExit("--api-key or LEGAL_GATEWAY_API_KEY is required off localhost")
    service = build_runtime_service(
        args.database,
        args.index_dir,
        args.model_cache_dir,
        args.llm_provider,
    )
    uvicorn.run(create_app(service, args.api_key), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
