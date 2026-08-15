"""Application service for the first review workflow."""

import hashlib
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import PurePath

from .llm import ModelClient
from .models import (
    AuthoritySearchRequest,
    Passage,
    ReviewRequest,
    ReviewResult,
    SourceDocument,
    SourceKind,
    UploadedReviewRequest,
)
from .review import review_document
from .search import hybrid_search, search_passages
from .semantic import ChromaSemanticIndex
from .sources import SourceStore

MAX_UPLOADED_DOCUMENT_BYTES = 100_000
SUPPORTED_UPLOAD_SUFFIXES = {".md", ".txt"}


def _validate_upload_name(document_name: str) -> None:
    """Allow only a simple Markdown or text filename, never a path."""
    if "/" in document_name or "\\" in document_name:
        raise ValueError("uploaded document name must not contain a path")
    if any(ord(character) < 32 for character in document_name):
        raise ValueError("uploaded document name contains a control character")
    if PurePath(document_name).suffix.lower() not in SUPPORTED_UPLOAD_SUFFIXES:
        raise ValueError("only .md and .txt uploads are supported")


def _uploaded_passages(source_id: str, text: str) -> list[Passage]:
    """Split temporary text on paragraphs while keeping passage IDs deterministic."""
    paragraphs = [
        paragraph.strip()
        for paragraph in re.split(r"\n\s*\n", text)
        if paragraph.strip()
    ]
    passages: list[Passage] = []
    for paragraph_number, paragraph in enumerate(paragraphs, start=1):
        for chunk_number, start in enumerate(range(0, len(paragraph), 4_000), start=1):
            chunk = paragraph[start : start + 4_000]
            passage_id = f"{source_id}-p{paragraph_number}-{chunk_number}"
            passages.append(
                Passage(
                    passage_id=passage_id,
                    source_id=source_id,
                    heading="Uploaded document",
                    locator=f"paragraph {paragraph_number}, part {chunk_number}",
                    text=chunk,
                    text_hash=hashlib.sha256(chunk.encode("utf-8")).hexdigest(),
                )
            )
    return passages


def _temporary_upload_source(
    request: UploadedReviewRequest,
) -> tuple[SourceDocument, list[Passage]]:
    """Create an in-memory contract record that can never become authority evidence."""
    _validate_upload_name(request.document_name)
    if "\x00" in request.document_text:
        raise ValueError("uploaded document contains a null character")
    if len(request.document_text.encode("utf-8")) > MAX_UPLOADED_DOCUMENT_BYTES:
        raise ValueError("uploaded document exceeds the 100000-byte limit")

    content_hash = hashlib.sha256(request.document_text.encode("utf-8")).hexdigest()
    source_id = f"uploaded-{content_hash[:24]}"
    source = SourceDocument(
        source_id=source_id,
        title=request.document_name,
        authority="User-provided document",
        jurisdiction=request.jurisdiction,
        source_kind=SourceKind.SYNTHETIC_CONTRACT,
        version_label="temporary-upload",
        effective_from=request.as_of,
        retrieved_at=datetime.now(timezone.utc),
        content_hash=content_hash,
        usage_note="Ephemeral user document; never treated as authority and never persisted.",
    )
    passages = _uploaded_passages(source_id, request.document_text)
    if not passages:
        raise ValueError("uploaded document contains no readable text")
    return source, passages


class ReviewService:
    """Coordinate the review workflow without owning transport concerns."""

    def __init__(
        self,
        store: SourceStore,
        model: ModelClient,
        semantic_index: ChromaSemanticIndex | None = None,
    ) -> None:
        self.store = store
        self.model = model
        self.semantic_index = semantic_index

    def review(self, request: ReviewRequest) -> ReviewResult:
        """Run one evidence-grounded document review."""
        return review_document(self.store, request, self.model, self.semantic_index)

    def review_uploaded(self, request: UploadedReviewRequest) -> ReviewResult:
        """Review one bounded upload using an ephemeral copy of the authority registry."""
        upload_source, upload_passages = _temporary_upload_source(request)
        temporary_store = SourceStore(sqlite3.connect(":memory:"))
        for source in self.store.list_sources():
            temporary_store.add_source(source, self.store.get_passages(source.source_id))
        temporary_store.add_source(upload_source, upload_passages)
        review_request = ReviewRequest(
            document_id=upload_source.source_id,
            document_name=request.document_name,
            requirement_text=request.requirement_text,
            jurisdiction=request.jurisdiction,
            as_of=request.as_of,
        )
        try:
            return review_document(
                temporary_store,
                review_request,
                self.model,
                self.semantic_index,
            )
        finally:
            temporary_store.connection.close()

    def search_authorities(self, request: AuthoritySearchRequest) -> list[Passage]:
        """Retrieve only in-scope authority passages for a read-only caller."""
        source_kinds = tuple(request.source_kinds or (
            SourceKind.LEGISLATION,
            SourceKind.GUIDANCE,
            SourceKind.SYNTHETIC_POLICY,
        ))
        if SourceKind.SYNTHETIC_CONTRACT in source_kinds:
            raise ValueError("synthetic contract sources are not authority search targets")
        if self.semantic_index is None:
            return search_passages(
                self.store,
                query=request.query,
                jurisdiction=request.jurisdiction,
                as_of=request.as_of,
                limit=request.limit,
                source_kinds=source_kinds,
            )
        return hybrid_search(
            self.store,
            semantic_index=self.semantic_index,
            query=request.query,
            jurisdiction=request.jurisdiction,
            as_of=request.as_of,
            limit=request.limit,
            source_kinds=source_kinds,
        )
