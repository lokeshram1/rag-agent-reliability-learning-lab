"""SQLite storage for local and demo learning-lab data."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def _connect(database_path: Path) -> Iterator[sqlite3.Connection]:
    """Yield a configured connection and always release its file handle."""
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database(database_path: Path) -> None:
    """Create the local schema and seed deterministic documents once."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS documents ("
            "id TEXT PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL)"
        )
        if connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0:
            sample_path = (
                Path(__file__).parents[1] / "sample_data" / "demo_documents.json"
            )
            documents = json.loads(sample_path.read_text(encoding="utf-8"))
            connection.executemany(
                "INSERT INTO documents (id, title, content) VALUES (?, ?, ?)",
                [(doc["id"], doc["title"], doc["content"]) for doc in documents],
            )
    initialize_ingestion_schema(database_path)


def initialize_ingestion_schema(database_path: Path) -> None:
    """Create uploaded-document tables without seeding demo content."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with _connect(database_path) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS ingested_documents ("
            "id TEXT PRIMARY KEY, document_name TEXT NOT NULL, file_type TEXT NOT NULL, "
            "content_hash TEXT NOT NULL UNIQUE, uploaded_at TEXT NOT NULL, "
            "chunk_count INTEGER NOT NULL)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS document_chunks ("
            "id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES ingested_documents(id) "
            "ON DELETE CASCADE, chunk_index INTEGER NOT NULL, page_number INTEGER, "
            "content TEXT NOT NULL, uploaded_at TEXT NOT NULL, "
            "UNIQUE(document_id, chunk_index))"
        )


def load_demo_documents(database_path: Path) -> list[dict[str, str]]:
    """Read seeded documents in stable order for display and indexing."""
    with sqlite3.connect(database_path) as connection:
        rows = connection.execute(
            "SELECT id, title, content FROM documents ORDER BY id"
        ).fetchall()
    return [dict(zip(("id", "title", "content"), row, strict=True)) for row in rows]


def find_ingested_document_by_hash(
    database_path: Path, content_hash: str
) -> dict | None:
    """Return an indexed document with this content hash, if one exists."""
    with _connect(database_path) as connection:
        row = connection.execute(
            "SELECT * FROM ingested_documents WHERE content_hash = ?", (content_hash,)
        ).fetchone()
    return dict(row) if row else None


def save_ingested_document(
    database_path: Path, document: dict, chunks: list[dict]
) -> None:
    """Persist an uploaded document and all extracted chunks atomically."""
    with _connect(database_path) as connection:
        connection.execute(
            "INSERT INTO ingested_documents "
            "(id, document_name, file_type, content_hash, uploaded_at, chunk_count) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                document["id"],
                document["document_name"],
                document["file_type"],
                document["content_hash"],
                document["uploaded_at"],
                len(chunks),
            ),
        )
        connection.executemany(
            "INSERT INTO document_chunks "
            "(id, document_id, chunk_index, page_number, content, uploaded_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [
                (
                    chunk["id"],
                    document["id"],
                    chunk["chunk_index"],
                    chunk["page_number"],
                    chunk["content"],
                    document["uploaded_at"],
                )
                for chunk in chunks
            ],
        )


def list_ingested_documents(database_path: Path) -> list[dict]:
    """List uploaded documents with their persisted chunk counts."""
    with _connect(database_path) as connection:
        rows = connection.execute(
            "SELECT d.id, d.document_name, d.file_type, d.content_hash, d.uploaded_at, "
            "COUNT(c.id) AS chunk_count FROM ingested_documents AS d "
            "LEFT JOIN document_chunks AS c ON c.document_id = d.id "
            "GROUP BY d.id ORDER BY d.uploaded_at DESC, d.document_name"
        ).fetchall()
    return [dict(row) for row in rows]


def load_document_chunks(database_path: Path, document_id: str) -> list[dict]:
    """Read a document's chunks in their original order."""
    with _connect(database_path) as connection:
        rows = connection.execute(
            "SELECT id, document_id, chunk_index, page_number, content, uploaded_at "
            "FROM document_chunks WHERE document_id = ? ORDER BY chunk_index",
            (document_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def delete_ingested_document(database_path: Path, document_id: str) -> bool:
    """Delete an uploaded document and its chunks, returning whether it existed."""
    with _connect(database_path) as connection:
        cursor = connection.execute(
            "DELETE FROM ingested_documents WHERE id = ?", (document_id,)
        )
    return cursor.rowcount > 0
