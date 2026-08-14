import hashlib
import sqlite3
from datetime import date, datetime, timezone

from chromadb import EmbeddingFunction

from legal_gateway.models import Passage, SourceDocument, SourceKind
from legal_gateway.search import hybrid_search
from legal_gateway.semantic import ChromaSemanticIndex, sentence_transformer_embedding
from legal_gateway.sources import SourceStore


class DemoEmbeddingFunction(EmbeddingFunction[list[str]]):
    """Small deterministic embedding double that includes a synonym mapping."""

    def __init__(self) -> None:
        """Initialize the stateless test embedding."""

    @staticmethod
    def name() -> str:
        """Return a stable Chroma embedding-function name."""
        return "demo-legal-embedding"

    @staticmethod
    def build_from_config(config: dict) -> "DemoEmbeddingFunction":
        """Rebuild the deterministic test embedding from its empty configuration."""
        return DemoEmbeddingFunction()

    def get_config(self) -> dict:
        """Return the serializable test configuration."""
        return {}

    def __call__(self, input: list[str]) -> list[list[float]]:
        vectors = []
        for text in input:
            words = text.lower().replace("notification", "report").replace("incidents", "incident")
            vectors.append(
                [
                    float(words.count("incident")),
                    float(words.count("report")),
                    float(words.count("record")),
                ]
            )
        return vectors


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def test_hybrid_search_finds_semantic_paraphrase_and_preserves_scope(tmp_path) -> None:
    connection = sqlite3.connect(":memory:")
    store = SourceStore(connection)
    source = SourceDocument(
        source_id="synthetic-requirement-v1",
        title="Synthetic requirement",
        authority="Synthetic fixture",
        jurisdiction="SG",
        source_kind=SourceKind.SYNTHETIC_POLICY,
        version_label="v1",
        effective_from=date(2026, 1, 1),
        retrieved_at=datetime(2026, 8, 15, tzinfo=timezone.utc),
        content_hash=_hash("source"),
        usage_note="Synthetic test fixture.",
    )
    passage = Passage(
        passage_id="synthetic-requirement-v1-p1",
        source_id=source.source_id,
        heading="Incident reporting",
        locator="4",
        text="A vendor must report security incidents to the responsible organization.",
        text_hash=_hash("passage"),
    )
    store.add_source(source, [passage])

    index = ChromaSemanticIndex(tmp_path / "chroma", DemoEmbeddingFunction())
    index.upsert_source(source, [passage])

    results = hybrid_search(
        store,
        index,
        query="incident notification",
        jurisdiction="SG",
        as_of=date(2026, 8, 15),
        source_kinds=(SourceKind.SYNTHETIC_POLICY,),
    )

    assert [result.passage_id for result in results] == ["synthetic-requirement-v1-p1"]
    connection.close()


def test_semantic_search_rejects_wrong_jurisdiction_filter(tmp_path) -> None:
    connection = sqlite3.connect(":memory:")
    store = SourceStore(connection)
    source = SourceDocument(
        source_id="synthetic-ph-source",
        title="Out-of-scope fixture",
        authority="Synthetic fixture",
        jurisdiction="PH",
        source_kind=SourceKind.SYNTHETIC_POLICY,
        version_label="v1",
        effective_from=date(2026, 1, 1),
        retrieved_at=datetime(2026, 8, 15, tzinfo=timezone.utc),
        content_hash=_hash("ph-source"),
        usage_note="Synthetic jurisdiction-isolation fixture.",
    )
    passage = Passage(
        passage_id="synthetic-ph-source-p1",
        source_id=source.source_id,
        heading="Scope",
        locator="1",
        text="A vendor must report security incidents.",
        text_hash=_hash("ph-passage"),
    )
    store.add_source(source, [passage])

    index = ChromaSemanticIndex(tmp_path / "chroma", DemoEmbeddingFunction())
    index.upsert_source(source, [passage])

    assert index.search(
        "incident notification",
        jurisdiction="SG",
        as_of=date(2026, 8, 15),
        source_kinds=(SourceKind.SYNTHETIC_POLICY,),
    ) == []
    connection.close()


def test_embedding_loader_rejects_arbitrary_remote_model_name() -> None:
    try:
        sentence_transformer_embedding("some-unreviewed-remote-model")
    except ValueError as error:
        assert "approved local model" in str(error)
    else:
        raise AssertionError("unreviewed remote model name was accepted")
