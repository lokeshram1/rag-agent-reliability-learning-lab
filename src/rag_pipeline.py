"""Grounded RAG orchestration over the existing retrieval service."""

from time import perf_counter

from src.answer_provider import AnswerProvider
from src.citations import build_citations
from src.confidence import calculate_confidence
from src.insufficient_evidence import refusal_reason
from src.rag_models import RAGResponse

REFUSAL_ANSWER = "I can’t answer from the indexed evidence."


class RAGPipeline:
    """Retrieve evidence, select supported sentences, and attach citations."""

    def __init__(self, retrieval_service, answer_provider: AnswerProvider) -> None:
        self.retrieval_service = retrieval_service
        self.answer_provider = answer_provider

    def answer(
        self,
        question: str,
        *,
        top_k: int = 5,
        document_id: str | None = None,
    ) -> RAGResponse:
        """Answer only with verbatim sentences supported by retrieved chunks."""
        started = perf_counter()
        normalized_question = question.strip() if isinstance(question, str) else ""
        retrieved_chunks = []
        statements = []
        grounded_statements = []
        citations = []

        if normalized_question:
            retrieved_chunks = self.retrieval_service.search(
                normalized_question, top_k=top_k, document_id=document_id
            )
            statements = self.answer_provider.generate(
                normalized_question, retrieved_chunks
            )
            grounded_statements, citations = build_citations(
                statements, retrieved_chunks
            )

        reason = refusal_reason(
            normalized_question, retrieved_chunks, grounded_statements, citations
        )
        confidence = calculate_confidence(citations)
        if reason:
            answer = REFUSAL_ANSWER
            citations = []
        else:
            rendered_statements = [
                f"{statement.text} "
                + " ".join(f"[{item}]" for item in statement.citation_ids)
                for statement in grounded_statements
            ]
            answer = f"{self.answer_provider.response_mode}.\n\n" + "\n".join(
                rendered_statements
            )

        return RAGResponse(
            question=normalized_question,
            answer=answer,
            response_mode=self.answer_provider.response_mode,
            confidence=confidence,
            citations=citations,
            retrieved_chunks=retrieved_chunks,
            refusal_reason=reason,
            latency_ms=max(0, round((perf_counter() - started) * 1000)),
        )
