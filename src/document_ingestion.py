"""Validated file extraction, chunking, persistence, and vector indexing."""

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pymupdf

from src.database import (
    delete_ingested_document,
    find_ingested_document_by_hash,
    initialize_ingestion_schema,
    list_ingested_documents,
    load_document_chunks,
    save_ingested_document,
)
from src.security import sanitize_filename
from src.vector_store import index_chunks, remove_document_chunks

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
SUPPORTED_TYPES = {".pdf", ".md", ".txt", ".json"}


class DocumentIngestionError(ValueError):
    """Base class for safe, user-displayable ingestion errors."""


class UnsupportedFileTypeError(DocumentIngestionError):
    """Raised when the uploaded extension is not supported."""


class DuplicateDocumentError(DocumentIngestionError):
    """Raised when the same file content has already been indexed."""


class DocumentIngestionService:
    """Ingest supported files into SQLite and a supplied Chroma collection."""

    def __init__(
        self,
        database_path: Path,
        collection,
        *,
        chunk_size: int = 1000,
        chunk_overlap: int = 100,
        max_file_size_bytes: int = MAX_FILE_SIZE_BYTES,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be between zero and chunk_size - 1")
        self.database_path = Path(database_path)
        initialize_ingestion_schema(self.database_path)
        self.collection = collection
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.max_file_size_bytes = max_file_size_bytes

    def ingest(self, file_name: str, file_bytes: bytes) -> dict:
        """Validate, extract, chunk, save, and index a file without API keys."""
        document_name = sanitize_filename(file_name)
        suffix = Path(document_name).suffix.casefold()
        if not document_name or suffix not in SUPPORTED_TYPES:
            raise UnsupportedFileTypeError(
                "Supported file types are PDF, Markdown, TXT, and JSON."
            )
        if len(file_bytes) > self.max_file_size_bytes:
            raise DocumentIngestionError(
                f"File exceeds the {self.max_file_size_bytes // (1024 * 1024)} MB size limit."
            )
        if not file_bytes:
            raise DocumentIngestionError("The uploaded file is empty.")

        content_hash = hashlib.sha256(file_bytes).hexdigest()
        if find_ingested_document_by_hash(self.database_path, content_hash):
            raise DuplicateDocumentError("This file has already been indexed.")

        pages = self._extract_pages(suffix, file_bytes)
        chunks = self._make_chunks(pages)
        if not chunks:
            raise DocumentIngestionError("No readable text was found in this file.")

        uploaded_at = datetime.now(UTC).isoformat()
        document = {
            "id": content_hash,
            "document_name": document_name,
            "file_type": suffix.lstrip("."),
            "content_hash": content_hash,
            "uploaded_at": uploaded_at,
        }
        for chunk in chunks:
            chunk["id"] = f"{content_hash}:{chunk['chunk_index']}"

        save_ingested_document(self.database_path, document, chunks)
        try:
            index_chunks(self.collection, document, chunks)
        except Exception:
            # SQLite and Chroma do not share a transaction; compensate on failure.
            delete_ingested_document(self.database_path, content_hash)
            remove_document_chunks(self.collection, content_hash)
            raise
        return {**document, "chunk_count": len(chunks)}

    def list_documents(self) -> list[dict]:
        """List uploaded files and their stored metadata."""
        return list_ingested_documents(self.database_path)

    def get_chunks(self, document_id: str) -> list[dict]:
        """Return an uploaded document's persisted chunks."""
        return load_document_chunks(self.database_path, document_id)

    def remove(self, document_id: str) -> bool:
        """Remove a document and its chunks from Chroma and SQLite."""
        if not any(doc["id"] == document_id for doc in self.list_documents()):
            return False
        remove_document_chunks(self.collection, document_id)
        return delete_ingested_document(self.database_path, document_id)

    @staticmethod
    def _extract_pages(suffix: str, file_bytes: bytes) -> list[tuple[int | None, str]]:
        try:
            if suffix == ".pdf":
                with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
                    return [
                        (index + 1, page.get_text()) for index, page in enumerate(pdf)
                    ]
            text = file_bytes.decode("utf-8-sig")
            if suffix == ".json":
                text = json.dumps(json.loads(text), ensure_ascii=False, indent=2)
            return [(None, text)]
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DocumentIngestionError(
                "The file is not valid UTF-8 or JSON."
            ) from exc
        except Exception as exc:
            if suffix == ".pdf":
                raise DocumentIngestionError(
                    "The PDF is damaged, encrypted, or could not be read."
                ) from exc
            raise

    def _make_chunks(self, pages: list[tuple[int | None, str]]) -> list[dict]:
        chunks = []
        for page_number, text in pages:
            cleaned = re.sub(r"\s+", " ", text).strip()
            for content in self.split_text(
                cleaned, self.chunk_size, self.chunk_overlap
            ):
                chunks.append(
                    {
                        "chunk_index": len(chunks),
                        "page_number": page_number,
                        "content": content,
                    }
                )
        return chunks

    @staticmethod
    def split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
        """Split text by character count, preferring word boundaries."""
        if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("Require chunk_size > chunk_overlap >= 0")
        cleaned = re.sub(r"\s+", " ", text).strip()
        chunks = []
        start = 0
        while start < len(cleaned):
            end = min(start + chunk_size, len(cleaned))
            if end < len(cleaned):
                boundary = cleaned.rfind(" ", start + chunk_size // 2, end)
                if boundary > start:
                    end = boundary
            chunk = cleaned[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end == len(cleaned):
                break
            next_start = max(end - chunk_overlap, start + 1)
            if chunk_overlap:
                word_boundary = cleaned.rfind(" ", start, next_start)
                if word_boundary >= start:
                    next_start = word_boundary + 1
            start = next_start
        return chunks
