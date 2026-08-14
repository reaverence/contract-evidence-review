"""Thin read-only stdio MCP boundary for the legal review service."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .llm import UnconfiguredModelClient
from .models import AuthoritySearchRequest, Passage, ReviewRequest
from .semantic import ChromaSemanticIndex, sentence_transformer_embedding
from .service import ReviewService
from .sources import SourceStore


def _source_payload(store: SourceStore, passage: Passage) -> dict[str, Any]:
    """Attach source provenance to one passage for an MCP response."""
    source = store.get_source(passage.source_id)
    return {
        "passage_id": passage.passage_id,
        "source_id": passage.source_id,
        "heading": passage.heading,
        "locator": passage.locator,
        "text": passage.text,
        "source": {
            "title": source.title,
            "authority": source.authority,
            "jurisdiction": source.jurisdiction,
            "source_kind": source.source_kind.value,
            "version_label": source.version_label,
            "effective_from": source.effective_from.isoformat(),
            "effective_to": source.effective_to.isoformat() if source.effective_to else None,
            "source_url": source.source_url,
        },
    }


def create_server(service: ReviewService) -> FastMCP:
    """Create the MCP server around an already-configured service."""
    server = FastMCP(
        "legal-evidence-obligations-gateway",
        instructions=(
            "Read-only evidence retrieval and review. Results are not legal advice; "
            "human review remains required."
        ),
    )

    @server.tool()
    def search_authorities(
        query: str,
        jurisdiction: str,
        as_of: str,
        limit: int = 5,
        source_kinds: list[str] | None = None,
    ) -> dict[str, Any]:
        """Search in-scope authority passages without changing stored data."""
        request = AuthoritySearchRequest(
            query=query.strip(),
            jurisdiction=jurisdiction.strip().upper(),
            as_of=date.fromisoformat(as_of),
            limit=limit,
            source_kinds=source_kinds,
        )
        passages = service.search_authorities(request)
        return {
            "results": [_source_payload(service.store, passage) for passage in passages],
            "not_legal_advice": True,
        }

    @server.tool()
    def review_document_against_requirement(
        document_id: str,
        requirement_text: str,
        jurisdiction: str,
        as_of: str,
    ) -> dict[str, Any]:
        """Review an allow-listed document against in-scope evidence."""
        request = ReviewRequest(
            document_id=document_id.strip(),
            requirement_text=requirement_text.strip(),
            jurisdiction=jurisdiction.strip().upper(),
            as_of=date.fromisoformat(as_of),
        )
        return service.review(request).model_dump(mode="json")

    return server


def _build_parser() -> argparse.ArgumentParser:
    """Build the local stdio server parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--index-dir", type=Path)
    parser.add_argument("--model-cache-dir", type=Path)
    return parser


def main() -> int:
    """Run the local stdio server with an explicit unconfigured-model boundary."""
    args = _build_parser().parse_args()
    database_path = args.database.resolve(strict=True)
    connection = sqlite3.connect(database_path)
    store = SourceStore(connection)
    semantic_index = None
    if args.index_dir is not None:
        with redirect_stdout(sys.stderr):
            semantic_index = ChromaSemanticIndex(
                args.index_dir.resolve(strict=True),
                sentence_transformer_embedding(
                    cache_folder=args.model_cache_dir,
                    local_files_only=True,
                ),
            )
    service = ReviewService(store, UnconfiguredModelClient(), semantic_index)
    create_server(service).run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
