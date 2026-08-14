"""Local runtime construction shared by the MCP and HTTP entry points."""

from __future__ import annotations

import sqlite3
import sys
from contextlib import redirect_stdout
from pathlib import Path

from .llm import UnconfiguredModelClient
from .semantic import ChromaSemanticIndex, sentence_transformer_embedding
from .service import ReviewService
from .sources import SourceStore


def build_runtime_service(
    database_path: Path,
    index_path: Path | None = None,
    model_cache_dir: Path | None = None,
) -> ReviewService:
    """Build the local service and keep its SQLite connection alive for the process."""
    database_path = database_path.resolve(strict=True)
    connection = sqlite3.connect(database_path, check_same_thread=False)
    store = SourceStore(connection)
    semantic_index = None
    if index_path is not None:
        with redirect_stdout(sys.stderr):
            semantic_index = ChromaSemanticIndex(
                index_path.resolve(strict=True),
                sentence_transformer_embedding(
                    cache_folder=model_cache_dir,
                    local_files_only=True,
                ),
            )
    return ReviewService(store, UnconfiguredModelClient(), semantic_index)
