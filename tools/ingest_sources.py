"""Ingest structured, allow-listed source snapshots into SQLite and a manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from legal_gateway.models import Passage, SourceDocument
from legal_gateway.sources import SourceStore


def _sha256_text(text: str) -> str:
    """Return a stable SHA-256 hash for UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _source_content_hash(source_data: dict[str, Any], passage_data: list[dict[str, Any]]) -> str:
    """Hash source metadata and passage content while excluding supplied hash fields."""
    canonical_source = {
        key: value for key, value in source_data.items() if key != "content_hash"
    }
    canonical_passages = [
        {key: value for key, value in passage.items() if key != "text_hash"}
        for passage in passage_data
    ]
    canonical = {"source": canonical_source, "passages": canonical_passages}
    serialized = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    return _sha256_text(serialized)


def load_source_file(path: Path) -> tuple[SourceDocument, list[Passage], str]:
    """Load and validate one structured source snapshot without touching the database."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{path.name}: root must be a JSON object")

    raw_source = raw.get("source")
    raw_passages = raw.get("passages")
    if not isinstance(raw_source, dict) or not isinstance(raw_passages, list):
        raise ValueError(f"{path.name}: expected source object and passages list")
    if raw_source.get("jurisdiction") != "SG":
        raise ValueError(f"{path.name}: only Singapore (SG) sources are enabled in this corpus")
    if not raw_passages:
        raise ValueError(f"{path.name}: passages must not be empty")

    source_data = dict(raw_source)
    source_kind = source_data.get("source_kind")
    review_status = raw.get("review_status")
    if source_kind in {"legislation", "guidance"}:
        if review_status != "approved":
            raise ValueError(
                f"{path.name}: real legal sources require review_status='approved'"
            )
        review_record = raw.get("review_record")
        required_review_fields = (
            "reviewer",
            "reviewed_at",
            "version_confirmed",
            "usage_confirmed",
            "effective_date_confirmed",
        )
        if not isinstance(review_record, dict) or any(
            not review_record.get(field) for field in required_review_fields
        ):
            raise ValueError(
                f"{path.name}: approved legal sources require a complete review_record"
            )
        if not source_data.get("source_url"):
            raise ValueError(f"{path.name}: approved legal sources require source_url")
    else:
        review_status = review_status or "synthetic_fixture"

    passage_data: list[dict[str, Any]] = []
    for raw_passage in raw_passages:
        if not isinstance(raw_passage, dict):
            raise ValueError(f"{path.name}: every passage must be an object")
        passage = dict(raw_passage)
        text = passage.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{path.name}: every passage needs non-empty text")
        passage["text_hash"] = _sha256_text(text)
        passage_data.append(passage)

    source_data["content_hash"] = _source_content_hash(source_data, passage_data)
    source = SourceDocument.model_validate(source_data)
    passages = [Passage.model_validate(passage) for passage in passage_data]
    if any(passage.source_id != source.source_id for passage in passages):
        raise ValueError(f"{path.name}: every passage source_id must match source_id")
    return source, passages, review_status


def ingest_directory(
    input_dir: Path,
    database_path: Path,
    manifest_path: Path,
) -> list[dict[str, Any]]:
    """Ingest all JSON snapshots into a new SQLite database and manifest."""
    input_dir = input_dir.resolve(strict=True)
    if not input_dir.is_dir():
        raise ValueError("input directory must be a directory")
    database_path = database_path.resolve()
    manifest_path = manifest_path.resolve()
    if database_path.exists():
        raise FileExistsError(f"database already exists: {database_path}")
    if manifest_path.exists():
        raise FileExistsError(f"manifest already exists: {manifest_path}")

    source_files = sorted(input_dir.glob("*.json"))
    if not source_files:
        raise ValueError(f"no JSON source snapshots found in {input_dir}")

    loaded_sources: list[tuple[Path, SourceDocument, list[Passage], str]] = []
    source_ids: set[str] = set()
    passage_ids: set[str] = set()
    for source_file in source_files:
        source, passages, review_status = load_source_file(source_file)
        if source.source_id in source_ids:
            raise ValueError(f"duplicate source_id: {source.source_id}")
        duplicate_passage_ids = passage_ids.intersection(
            passage.passage_id for passage in passages
        )
        if duplicate_passage_ids:
            duplicate_ids = ", ".join(sorted(duplicate_passage_ids))
            raise ValueError(f"duplicate passage_id: {duplicate_ids}")
        source_ids.add(source.source_id)
        passage_ids.update(passage.passage_id for passage in passages)
        loaded_sources.append((source_file, source, passages, review_status))

    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    try:
        store = SourceStore(connection)
        manifest_sources: list[dict[str, Any]] = []
        for source_file, source, passages, review_status in loaded_sources:
            store.add_source(source, passages)
            manifest_sources.append(
                {
                    "source_id": source.source_id,
                    "title": source.title,
                    "source_kind": source.source_kind.value,
                    "jurisdiction": source.jurisdiction,
                    "version_label": source.version_label,
                    "effective_from": source.effective_from.isoformat(),
                    "effective_to": source.effective_to.isoformat()
                    if source.effective_to
                    else None,
                    "content_hash": source.content_hash,
                    "snapshot_sha256": source.snapshot_sha256,
                    "passage_count": len(passages),
                    "review_status": review_status,
                    "snapshot_path": str(source_file.relative_to(input_dir)),
                }
            )
    finally:
        connection.close()

    manifest = {
        "manifest_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "jurisdiction": "SG",
        "sources": manifest_sources,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest_sources


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    return parser


def main() -> int:
    """Run ingestion and return a shell-friendly exit code."""
    args = _build_parser().parse_args()
    try:
        entries = ingest_directory(args.input_dir, args.database, args.manifest)
    except (FileExistsError, OSError, ValueError, ValidationError, json.JSONDecodeError) as error:
        print(f"ingestion failed: {error}")
        return 2
    print(f"ingested {len(entries)} source(s) into {args.database}")
    print(f"wrote manifest to {args.manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
