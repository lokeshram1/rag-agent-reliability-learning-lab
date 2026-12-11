"""Structured data models for grounded RAG responses and citations."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AnswerStatement:
    """A factual sentence tied to one retrieved vector record."""

    text: str
    source_record_id: str


@dataclass(frozen=True)
class GroundedStatement:
    """An answer sentence and the citation identifiers supporting it."""

    text: str
    citation_ids: tuple[str, ...]


@dataclass(frozen=True)
class Citation:
    """Traceable source metadata for a statement in the answer."""

    citation_id: str
    document_id: str
    document_name: str
    source_type: str
    page_number: int | None
    chunk_index: int
    record_id: str
    excerpt: str
    similarity: float


@dataclass
class RAGResponse:
    """Complete structured response returned by the RAG pipeline."""

    question: str
    answer: str
    response_mode: str
    confidence: float | None
    citations: list[Citation] = field(default_factory=list)
    retrieved_chunks: list[dict] = field(default_factory=list)
    refusal_reason: str | None = None
    latency_ms: int = 0
