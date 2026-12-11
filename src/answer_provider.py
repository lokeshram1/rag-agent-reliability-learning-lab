"""Provider interface for generating answers from retrieved evidence."""

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from src.rag_models import AnswerStatement


@runtime_checkable
class AnswerProvider(Protocol):
    """Interface for answer providers that must point to retrieved records."""

    response_mode: str

    def generate(
        self, question: str, retrieved_chunks: Sequence[dict]
    ) -> list[AnswerStatement]:
        """Return factual statements with the record ID that supports each."""
