"""Build a rebuildable Chroma semantic index from the authoritative SQLite registry."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from legal_gateway.semantic import (
    DEFAULT_EMBEDDING_MODEL,
    ChromaSemanticIndex,
    sentence_transformer_embedding,
)
from legal_gateway.sources import SourceStore


def build_index(
    database_path: Path,
    index_path: Path,
    model_name: str = DEFAULT_EMBEDDING_MODEL,
    device: str = "cpu",
    model_cache_dir: Path | None = None,
) -> int:
    """Build a new Chroma index from every source in an existing SQLite registry."""
    database_path = database_path.resolve(strict=True)
    index_path = index_path.resolve()
    if index_path.exists() and any(index_path.iterdir()):
        raise FileExistsError(f"semantic index directory is not empty: {index_path}")

    connection = sqlite3.connect(database_path)
    try:
        store = SourceStore(connection)
        semantic_index = ChromaSemanticIndex(
            index_path,
            embedding_function=sentence_transformer_embedding(
                model_name,
                device,
                cache_folder=model_cache_dir,
            ),
        )
        passage_count = 0
        for source in store.list_sources():
            passages = store.get_passages(source.source_id)
            semantic_index.upsert_source(source, passages)
            passage_count += len(passages)
        return passage_count
    finally:
        connection.close()


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--index-dir", type=Path, required=True)
    parser.add_argument("--model-name", default=DEFAULT_EMBEDDING_MODEL)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--model-cache-dir", type=Path)
    return parser


def main() -> int:
    """Build the index and return a shell-friendly exit code."""
    args = _build_parser().parse_args()
    try:
        passage_count = build_index(
            args.database,
            args.index_dir,
            model_name=args.model_name,
            device=args.device,
            model_cache_dir=args.model_cache_dir,
        )
    except (FileExistsError, OSError, ValueError) as error:
        print(f"semantic index build failed: {error}")
        return 2
    print(f"indexed {passage_count} passage(s) into {args.index_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
