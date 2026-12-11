"""Key-free semantic-style retrieval over the shared Chroma collection."""

from typing import Any

from src.vector_store import DIMENSIONS, embed_text

MAX_TOP_K = 50


def embed_query(query: str) -> list[float]:
    """Create a deterministic query vector using the shared demo embedding."""
    return embed_text(query)


def format_similarity(similarity: float) -> str:
    """Format a cosine similarity value consistently for the explorer UI."""
    return f"{similarity:.3f}"


class RetrievalService:
    """Search demo documents and uploaded chunks in one Chroma collection."""

    def __init__(self, collection: Any) -> None:
        self.collection = collection

    @staticmethod
    def _source_type(metadata: dict) -> str:
        source_type = metadata.get("source_type")
        if source_type:
            return source_type
        # Preserve compatibility with Stage 2 vectors created before this field existed.
        return "uploaded" if metadata.get("file_type", "demo") != "demo" else "demo"

    def list_sources(self) -> list[dict]:
        """Return distinct document options available for source filtering."""
        records = self.collection.get(include=["metadatas"])
        sources = {}
        for record_id, metadata in zip(
            records["ids"], records["metadatas"], strict=True
        ):
            metadata = metadata or {}
            document_id = metadata.get("document_id", record_id)
            source_type = self._source_type(metadata)
            document_name = metadata.get(
                "document_name", metadata.get("title", record_id)
            )
            sources[document_id] = {
                "document_id": document_id,
                "document_name": document_name,
                "source_type": source_type,
                "file_type": metadata.get("file_type", "demo"),
            }
        return sorted(
            sources.values(), key=lambda source: source["document_name"].casefold()
        )

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        document_id: str | None = None,
    ) -> list[dict]:
        """Return the closest positive-similarity chunks and source metadata."""
        if not query or not query.strip() or self.collection.count() == 0:
            return []
        if not 1 <= top_k <= MAX_TOP_K:
            raise ValueError(f"top_k must be between 1 and {MAX_TOP_K}")

        query_embedding = embed_query(query)
        if len(query_embedding) != DIMENSIONS or not any(query_embedding):
            return []

        where = {"document_id": document_id} if document_id else None
        if where:
            count = len(self.collection.get(where=where, include=[])["ids"])
        else:
            count = self.collection.count()
        if count == 0:
            return []
        response = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, count),
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        results = []
        for record_id, text, metadata, distance in zip(
            response["ids"][0],
            response["documents"][0],
            response["metadatas"][0],
            response["distances"][0],
            strict=True,
        ):
            metadata = metadata or {}
            similarity = 1.0 - float(distance)
            if similarity <= 0:
                continue
            results.append(
                {
                    "matching_text": text,
                    "similarity": similarity,
                    "similarity_formatted": format_similarity(similarity),
                    "distance": float(distance),
                    "distance_formatted": format_similarity(float(distance)),
                    "document_name": metadata.get(
                        "document_name", metadata.get("title", record_id)
                    ),
                    "source_type": self._source_type(metadata),
                    "file_type": metadata.get("file_type", "demo"),
                    "page_number": metadata.get("page_number"),
                    "chunk_index": metadata.get("chunk_index", 0),
                    "document_id": metadata.get("document_id", record_id),
                    "record_id": record_id,
                }
            )
        return results
