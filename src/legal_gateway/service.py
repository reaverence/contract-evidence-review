"""Application service for the first review workflow."""

from .llm import ModelClient
from .models import ReviewRequest, ReviewResult
from .review import review_document
from .sources import SourceStore


class ReviewService:
    """Coordinate the review workflow without owning transport concerns."""

    def __init__(self, store: SourceStore, model: ModelClient) -> None:
        self.store = store
        self.model = model

    def review(self, request: ReviewRequest) -> ReviewResult:
        """Run one evidence-grounded document review."""
        return review_document(self.store, request, self.model)
