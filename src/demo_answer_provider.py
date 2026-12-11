"""Deterministic extractive provider; it does not call or simulate an LLM."""

import re
from collections.abc import Sequence

from src.rag_models import AnswerStatement

RESPONSE_MODE = "Demo grounded response"
_STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "can",
    "does",
    "for",
    "from",
    "give",
    "how",
    "i",
    "in",
    "is",
    "it",
    "me",
    "of",
    "on",
    "or",
    "please",
    "should",
    "tell",
    "that",
    "the",
    "this",
    "to",
    "use",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
}


class DemoGroundedAnswerProvider:
    """Select verbatim relevant sentences from retrieved text as the answer."""

    response_mode = RESPONSE_MODE

    def __init__(self, max_statements: int = 3) -> None:
        if max_statements < 1:
            raise ValueError("max_statements must be at least one")
        self.max_statements = max_statements

    def generate(
        self, question: str, retrieved_chunks: Sequence[dict]
    ) -> list[AnswerStatement]:
        query_terms = self._terms(question) - _STOP_WORDS
        if not query_terms:
            return []

        candidates = []
        seen = set()
        for chunk in retrieved_chunks:
            for sentence in re.split(r"(?<=[.!?])\s+", chunk["matching_text"]):
                sentence = sentence.strip()
                normalized = sentence.casefold()
                if not sentence or normalized in seen:
                    continue
                overlap = len(query_terms & self._terms(sentence))
                if overlap:
                    seen.add(normalized)
                    candidates.append(
                        (
                            overlap / len(query_terms),
                            float(chunk.get("similarity", 0.0)),
                            sentence,
                            chunk["record_id"],
                        )
                    )

        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [
            AnswerStatement(text=item[2], source_record_id=item[3])
            for item in candidates[: self.max_statements]
        ]

    @staticmethod
    def _terms(text: str) -> set[str]:
        return set(re.findall(r"[a-z0-9]+", text.casefold()))
