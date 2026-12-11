"""Deterministic, key-free embeddings and Chroma vector indexing for the demo."""

import hashlib
import re
from pathlib import Path
from typing import Any

import chromadb

from src.security import validate_metadata

DIMENSIONS = 128


def embed_text(text: str) -> list[float]:
    """Map tokens to a stable signed-hash vector without a model download."""
    vector = [0.0] * DIMENSIONS
    tokens = re.findall(r"[a-z0-9]+", text.casefold())
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % DIMENSIONS
        vector[index] += 1.0 if digest[4] & 1 else -1.0
    magnitude = sum(value * value for value in vector) ** 0.5
    return [value / magnitude for value in vector] if magnitude else vector


def build_collection(
    documents: list[dict[str, str]], storage_path: Path | None = None
) -> Any:
    """Create or refresh the demo Chroma collection from SQLite documents."""
    client = (
        chromadb.PersistentClient(path=str(storage_path))
        if storage_path is not None
        else chromadb.EphemeralClient()
    )
    collection = client.get_or_create_collection(
        name="learning_lab_demo", metadata={"hnsw:space": "cosine"}
    )
    if documents:
        collection.upsert(
            ids=[doc["id"] for doc in documents],
            documents=[doc["content"] for doc in documents],
            metadatas=[
                {
                    "title": doc["title"],
                    "document_id": doc["id"],
                    "document_name": doc["title"],
                    "source_type": "demo",
                    "file_type": "demo",
                    "chunk_index": 0,
                }
                for doc in documents
            ],
            embeddings=[embed_text(doc["content"]) for doc in documents],
        )
    return collection


def index_chunks(collection: Any, document: dict, chunks: list[dict]) -> None:
    """Upsert extracted chunks and searchable metadata into Chroma."""
    if not chunks:
        return
    metadatas = [
        {
            "document_id": document["id"],
            "document_name": document["document_name"],
            "source_type": "uploaded",
            "file_type": document["file_type"],
            "chunk_index": chunk["chunk_index"],
            "uploaded_at": document["uploaded_at"],
            **(
                {"page_number": chunk["page_number"]}
                if chunk["page_number"] is not None
                else {}
            ),
        }
        for chunk in chunks
    ]
    if not all(validate_metadata(metadata) for metadata in metadatas):
        raise ValueError("Document metadata is malformed or exceeds safe limits.")
    collection.upsert(
        ids=[chunk["id"] for chunk in chunks],
        documents=[chunk["content"] for chunk in chunks],
        metadatas=metadatas,
        embeddings=[embed_text(chunk["content"]) for chunk in chunks],
    )


def remove_document_chunks(collection: Any, document_id: str) -> None:
    """Remove all indexed chunks belonging to one uploaded document."""
    collection.delete(where={"document_id": document_id})
