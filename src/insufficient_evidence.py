"""Rules for refusing responses that lack sufficiently strong evidence."""

from collections.abc import Sequence

from src.rag_models import Citation, GroundedStatement

MINIMUM_EVIDENCE_SIMILARITY = 0.15


def refusal_reason(
    question: str,
    retrieved_chunks: Sequence[dict],
    statements: Sequence[GroundedStatement],
    citations: Sequence[Citation],
) -> str | None:
    """Return a plain-language refusal reason when evidence is insufficient."""
    if not question.strip():
        return "Enter a question before asking for a grounded response."
    if not retrieved_chunks:
        return "No matching source evidence was found in the indexed documents."
    if not statements:
        return "The retrieved text does not contain a sentence that directly supports an answer."
    if not citations:
        return "No source chunk could be cited for the answer."
    if min(citation.similarity for citation in citations) < MINIMUM_EVIDENCE_SIMILARITY:
        return "At least one cited evidence match is too weak to answer reliably."
    return None
