"""Transparent, illustrative evidence-match confidence calculation."""

from collections.abc import Sequence

from src.rag_models import Citation


def calculate_confidence(citations: Sequence[Citation]) -> float | None:
    """Average cited-chunk cosine similarity, clamped to the 0–1 range."""
    if not citations:
        return None
    scores = [max(0.0, min(1.0, citation.similarity)) for citation in citations]
    return round(sum(scores) / len(scores), 3)
