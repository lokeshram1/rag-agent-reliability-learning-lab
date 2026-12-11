"""Official sample document helpers for the browser-based learner flow."""

import hashlib
from pathlib import Path
from typing import Protocol

SAMPLE_DOCUMENT_FILENAME = "learner_demo_document.md"
SAMPLE_DOCUMENT_PATH = (
    Path(__file__).parents[1] / "sample_data" / SAMPLE_DOCUMENT_FILENAME
)

SUPPORTED_SAMPLE_QUESTIONS = (
    "What is retrieval-augmented generation?",
    "Why are citations important in a RAG system?",
    "When should an AI assistant refuse to answer?",
    "How can prompt injection affect an AI assistant?",
    "What should an agent record during its workflow?",
    "Why is human review useful for uncertain answers?",
)
UNSUPPORTED_SAMPLE_QUESTION = "What is the population of Mars?"
SAMPLE_QUESTION_OPTIONS = (
    *SUPPORTED_SAMPLE_QUESTIONS,
    f"Unsupported example: {UNSUPPORTED_SAMPLE_QUESTION}",
)


class IngestionService(Protocol):
    """Small interface needed by the sample helper and isolated tests."""

    def ingest(self, file_name: str, file_bytes: bytes) -> dict: ...

    def list_documents(self) -> list[dict]: ...


def load_sample_bytes(path: Path = SAMPLE_DOCUMENT_PATH) -> bytes:
    """Read the checked-in learner sample for download or normal ingestion."""
    return path.read_bytes()


def sample_content_hash(file_bytes: bytes | None = None) -> str:
    """Return the stable SHA-256 identifier for official sample content."""
    content = load_sample_bytes() if file_bytes is None else file_bytes
    return hashlib.sha256(content).hexdigest()


def is_official_sample_content(file_bytes: bytes) -> bool:
    """Recognize the official sample by content, regardless of upload filename."""
    return sample_content_hash(file_bytes) == sample_content_hash()


def is_official_sample_document(document: dict) -> bool:
    """Identify its indexed record from the ingestion service's content hash."""
    expected_hash = sample_content_hash()
    return (
        document.get("id") == expected_hash
        or document.get("content_hash") == expected_hash
    )


def find_official_sample(service: IngestionService) -> dict | None:
    """Return the official sample record if it is already indexed."""
    return next(
        (
            item
            for item in service.list_documents()
            if is_official_sample_document(item)
        ),
        None,
    )


def ensure_official_sample(service: IngestionService) -> tuple[dict, bool]:
    """Ingest the official sample through the ordinary pipeline only once.

    Returns the stored record and whether this call created it. The content hash
    is the same stable ID used by DocumentIngestionService for duplicate checks.
    """
    existing = find_official_sample(service)
    if existing is not None:
        return existing, False

    result = service.ingest(SAMPLE_DOCUMENT_FILENAME, load_sample_bytes())
    return result, True
