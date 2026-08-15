"""SQLite-backed source and passage registry for the local MVP."""

import sqlite3
from datetime import date

from .models import Passage, SourceDocument


class SourceStore:
    """Store versioned source metadata and citeable passages in SQLite."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.connection.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self) -> None:
        """Create the authoritative metadata tables and the rebuildable FTS index."""
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS source_documents (
                source_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                authority TEXT NOT NULL,
                jurisdiction TEXT NOT NULL,
                source_url TEXT,
                source_kind TEXT NOT NULL,
                version_label TEXT NOT NULL,
                effective_from TEXT NOT NULL,
                effective_to TEXT,
                retrieved_at TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                snapshot_sha256 TEXT,
                usage_note TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS passages (
                passage_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL REFERENCES source_documents(source_id),
                heading TEXT NOT NULL,
                locator TEXT NOT NULL,
                text TEXT NOT NULL,
                text_hash TEXT NOT NULL
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS passages_fts USING fts5(
                passage_id UNINDEXED,
                source_id UNINDEXED,
                heading,
                text
            );
            """
        )
        columns = {
            row[1]
            for row in self.connection.execute("PRAGMA table_info(source_documents)")
        }
        if "snapshot_sha256" not in columns:
            self.connection.execute(
                "ALTER TABLE source_documents ADD COLUMN snapshot_sha256 TEXT"
            )
            self.connection.commit()

    def add_source(self, source: SourceDocument, passages: list[Passage]) -> None:
        """Insert one source and its passages, rejecting mismatched passage ownership."""
        if any(passage.source_id != source.source_id for passage in passages):
            raise ValueError("every passage must belong to the inserted source")

        self.connection.execute(
            """
            INSERT INTO source_documents (
                source_id, title, authority, jurisdiction, source_url, source_kind,
                version_label, effective_from, effective_to, retrieved_at, content_hash,
                snapshot_sha256, usage_note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source.source_id,
                source.title,
                source.authority,
                source.jurisdiction,
                source.source_url,
                source.source_kind.value,
                source.version_label,
                source.effective_from.isoformat(),
                source.effective_to.isoformat() if source.effective_to else None,
                source.retrieved_at.isoformat(),
                source.content_hash,
                source.snapshot_sha256,
                source.usage_note,
            ),
        )
        for passage in passages:
            self.connection.execute(
                """
                INSERT INTO passages (passage_id, source_id, heading, locator, text, text_hash)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    passage.passage_id,
                    passage.source_id,
                    passage.heading,
                    passage.locator,
                    passage.text,
                    passage.text_hash,
                ),
            )
            self.connection.execute(
                "INSERT INTO passages_fts "
                "(passage_id, source_id, heading, text) VALUES (?, ?, ?, ?)",
                (passage.passage_id, passage.source_id, passage.heading, passage.text),
            )
        self.connection.commit()

    def get_passages(self, source_id: str) -> list[Passage]:
        """Return all passages for an allow-listed source ID."""
        rows = self.connection.execute(
            """
            SELECT passage_id, source_id, heading, locator, text, text_hash
            FROM passages
            WHERE source_id = ?
            ORDER BY rowid
            """,
            (source_id,),
        ).fetchall()
        return [Passage.model_validate(dict(row)) for row in rows]

    def get_source(self, source_id: str) -> SourceDocument:
        """Return one source record or raise when its ID is not present."""
        row = self.connection.execute(
            """
            SELECT source_id, title, authority, jurisdiction, source_url, source_kind,
                   version_label, effective_from, effective_to, retrieved_at, content_hash,
                   snapshot_sha256, usage_note
            FROM source_documents
            WHERE source_id = ?
            """,
            (source_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"unknown source_id: {source_id}")
        return SourceDocument.model_validate(dict(row))

    def list_sources(self) -> list[SourceDocument]:
        """Return all source records in stable ID order."""
        rows = self.connection.execute(
            """
            SELECT source_id, title, authority, jurisdiction, source_url, source_kind,
                   version_label, effective_from, effective_to, retrieved_at, content_hash,
                   snapshot_sha256, usage_note
            FROM source_documents
            ORDER BY source_id
            """
        ).fetchall()
        return [SourceDocument.model_validate(dict(row)) for row in rows]

    def source_is_allowed(self, source_id: str, jurisdiction: str, as_of: date) -> bool:
        """Check that a source exists, matches jurisdiction, and is effective on a date."""
        row = self.connection.execute(
            """
            SELECT 1
            FROM source_documents
            WHERE source_id = ?
              AND jurisdiction = ?
              AND effective_from <= ?
              AND (effective_to IS NULL OR effective_to >= ?)
            """,
            (source_id, jurisdiction, as_of.isoformat(), as_of.isoformat()),
        ).fetchone()
        return row is not None
