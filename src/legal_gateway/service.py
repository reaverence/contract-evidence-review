"""Application service for the first review workflow."""

from .llm import ModelClient
from .models import AuthoritySearchRequest, Passage, ReviewRequest, ReviewResult, SourceKind
from .review import review_document
from .search import hybrid_search, search_passages
from .semantic import ChromaSemanticIndex
from .sources import SourceStore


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
