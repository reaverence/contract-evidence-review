"""Chroma-backed semantic passage index derived from the SQLite registry."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import chromadb
from chromadb import EmbeddingFunction

from .models import Passage, SourceDocument, SourceKind

DEFAULT_EMBEDDING_MODEL = "all-MiniLM-L6-v2"


class ChromaSemanticIndex:
    """Persist and query passage embeddings while keeping source metadata attached."""

    def __init__(
        self,
        index_path: Path,
        embedding_function: EmbeddingFunction[list[str]],
        collection_name: str = "legal_passages",
    ) -> None:
        self.client = chromadb.PersistentClient(path=str(index_path))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=embedding_function,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_source(self, source: SourceDocument, passages: list[Passage]) -> None:
        """Index passages and the metadata required for scope filtering and citation checks."""
        if not passages:
            return
        as_of_end = source.effective_to.toordinal() if source.effective_to else 3_652_058
        metadatas = [
            {
                "source_id": source.source_id,
                "passage_id": passage.passage_id,
                "heading": passage.heading,
                "locator": passage.locator,
                "text_hash": passage.text_hash,
                "jurisdiction": source.jurisdiction,
                "source_kind": source.source_kind.value,
                "effective_from_ordinal": source.effective_from.toordinal(),
                "effective_to_ordinal": as_of_end,
            }
            for passage in passages
        ]
        self.collection.upsert(
            ids=[passage.passage_id for passage in passages],
            documents=[passage.text for passage in passages],
            metadatas=metadatas,
        )

    def search(
        self,
        query: str,
        jurisdiction: str,
        as_of: date,
        limit: int = 5,
        source_kinds: tuple[SourceKind, ...] | None = None,
    ) -> list[Passage]:
        """Return semantically similar passages filtered by jurisdiction and effective date."""
        if limit < 1 or limit > 50:
            raise ValueError("limit must be between 1 and 50")

        ordinal = as_of.toordinal()
        filters: list[dict[str, Any]] = [
            {"jurisdiction": jurisdiction},
            {"effective_from_ordinal": {"$lte": ordinal}},
            {"effective_to_ordinal": {"$gte": ordinal}},
        ]
        if source_kinds:
            filters.append({"source_kind": {"$in": [kind.value for kind in source_kinds]}})

        result = self.collection.query(
            query_texts=[query],
            n_results=limit,
            where={"$and": filters},
        )
        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        passages: list[Passage] = []
        for passage_id, document, metadata in zip(ids, documents, metadatas, strict=True):
            passage_data = dict(metadata)
            passage_data["passage_id"] = passage_id
            passage_data["text"] = document
            passages.append(Passage.model_validate(passage_data))
        return passages


def sentence_transformer_embedding(
    model_name: str = DEFAULT_EMBEDDING_MODEL,
    device: str = "cpu",
    cache_folder: Path | None = None,
    local_files_only: bool = False,
) -> EmbeddingFunction[list[str]]:
    """Create the explicit local embedding function used by the semantic-index command."""
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

    model_path = Path(model_name)
    if model_name != DEFAULT_EMBEDDING_MODEL and not model_path.is_dir():
        raise ValueError(
            "model_name must be the approved local model name or an existing local model directory"
        )

    options: dict[str, Any] = {
        "model_name": model_name,
        "device": device,
        "normalize_embeddings": True,
        "trust_remote_code": False,
        "local_files_only": local_files_only,
    }
    if cache_folder is not None:
        options["cache_folder"] = str(cache_folder)
    return SentenceTransformerEmbeddingFunction(
        **options,
    )
