"""Filtered, explainable full-text search over the source registry."""

import re
from datetime import date

from .models import Passage, SourceKind
from .semantic import ChromaSemanticIndex
from .sources import SourceStore


def _safe_fts_query(query: str) -> str:
    """Convert user text into a small, parameterized FTS5 AND query."""
    terms = re.findall(r"[A-Za-z0-9][A-Za-z0-9_-]{1,}", query.lower())
    if not terms:
        return ""
    return " AND ".join(f'"{term.replace(chr(34), "")}"' for term in terms[:12])


def search_passages(
    store: SourceStore,
    query: str,
    jurisdiction: str,
    as_of: date,
    limit: int = 5,
    source_kinds: tuple[SourceKind, ...] | None = None,
) -> list[Passage]:
    """Return ranked passages that match the requested legal scope and source kinds."""
    if limit < 1 or limit > 50:
        raise ValueError("limit must be between 1 and 50")

    fts_query = _safe_fts_query(query)
    if not fts_query:
        return []

    kind_filter = ""
    kind_values: tuple[str, ...] = ()
    if source_kinds:
        placeholders = ", ".join("?" for _ in source_kinds)
        kind_filter = f"AND s.source_kind IN ({placeholders})"
        kind_values = tuple(source_kind.value for source_kind in source_kinds)

    rows = store.connection.execute(
        f"""
        SELECT p.passage_id, p.source_id, p.heading, p.locator, p.text, p.text_hash
        FROM passages_fts AS f
        JOIN passages AS p ON p.passage_id = f.passage_id
        JOIN source_documents AS s ON s.source_id = p.source_id
        WHERE passages_fts MATCH ?
          AND s.jurisdiction = ?
          AND s.effective_from <= ?
          AND (s.effective_to IS NULL OR s.effective_to >= ?)
          {kind_filter}
        ORDER BY bm25(passages_fts)
        LIMIT ?
        """,
        (fts_query, jurisdiction, as_of.isoformat(), as_of.isoformat(), *kind_values, limit),
    ).fetchall()
    return [Passage.model_validate(dict(row)) for row in rows]


def hybrid_search(
    store: SourceStore,
    semantic_index: ChromaSemanticIndex,
    query: str,
    jurisdiction: str,
    as_of: date,
    limit: int = 5,
    source_kinds: tuple[SourceKind, ...] | None = None,
) -> list[Passage]:
    """Merge exact and semantic results with exact matches first and stable deduplication."""
    exact_results = search_passages(
        store,
        query=query,
        jurisdiction=jurisdiction,
        as_of=as_of,
        limit=limit,
        source_kinds=source_kinds,
    )
    semantic_results = semantic_index.search(
        query=query,
        jurisdiction=jurisdiction,
        as_of=as_of,
        limit=limit,
        source_kinds=source_kinds,
    )
    merged: list[Passage] = []
    seen_ids: set[str] = set()
    for passage in [*exact_results, *semantic_results]:
        if passage.passage_id in seen_ids:
            continue
        seen_ids.add(passage.passage_id)
        merged.append(passage)
        if len(merged) == limit:
            break
    return merged
