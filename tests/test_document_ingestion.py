"""Isolated tests for document extraction, persistence, and vector indexing."""

from pathlib import Path

import pymupdf
import pytest

from src.document_ingestion import (
    DocumentIngestionError,
    DocumentIngestionService,
    DuplicateDocumentError,
    UnsupportedFileTypeError,
)
from src.vector_store import build_collection, embed_text


@pytest.fixture
def ingestion(tmp_path):
    database_path = tmp_path / "isolated.sqlite3"
    collection = build_collection([], tmp_path / "isolated-chroma")
    service = DocumentIngestionService(
        database_path, collection, chunk_size=80, chunk_overlap=10
    )
    return service, collection


@pytest.fixture
def upload_file(tmp_path):
    def upload(service, file_name: str, file_bytes: bytes):
        stored_name = file_name.replace("\\", "/").rsplit("/", 1)[-1]
        file_path = tmp_path / "uploads" / stored_name
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(file_bytes)
        return service.ingest(file_name, file_path.read_bytes())

    return upload


def make_pdf(text: str) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    contents = document.tobytes()
    document.close()
    return contents


def test_pdf_text_extraction_and_page_metadata(ingestion, upload_file):
    service, collection = ingestion
    result = upload_file(service, "guide.pdf", make_pdf("PDF text extraction example"))

    chunks = service.get_chunks(result["id"])
    vector_metadata = collection.get(
        where={"document_id": result["id"]}, include=["metadatas"]
    )["metadatas"][0]
    assert "PDF text extraction example" in chunks[0]["content"]
    assert chunks[0]["page_number"] == 1
    assert vector_metadata["page_number"] == 1
    assert vector_metadata["file_type"] == "pdf"
    assert vector_metadata["uploaded_at"] == result["uploaded_at"]


def test_markdown_extraction(ingestion, upload_file):
    service, _ = ingestion
    result = upload_file(service, "notes.md", b"# Reliability\n\nUse **clear checks**.")

    assert "# Reliability" in service.get_chunks(result["id"])[0]["content"]


def test_txt_extraction_cleans_unnecessary_whitespace(ingestion, upload_file):
    service, _ = ingestion
    result = upload_file(service, "notes.txt", b"  first line\n\n   second   line  ")

    assert service.get_chunks(result["id"])[0]["content"] == "first line second line"


def test_json_extraction(ingestion, upload_file):
    service, _ = ingestion
    result = upload_file(service, "record.json", b'{"topic":"agents","safe":true}')

    chunk = service.get_chunks(result["id"])[0]
    assert '"topic": "agents"' in chunk["content"]
    assert '"safe": true' in chunk["content"]


def test_chunking_respects_size_overlap_and_whitespace():
    chunks = DocumentIngestionService.split_text(
        "  alpha   beta gamma delta epsilon  ", chunk_size=14, chunk_overlap=3
    )

    assert chunks == ["alpha beta", "beta gamma", "gamma delta", "delta epsilon"]
    assert all(len(chunk) <= 14 for chunk in chunks)


def test_upload_and_chunk_metadata_are_preserved_in_sqlite_and_chroma(
    ingestion, upload_file
):
    service, collection = ingestion
    result = upload_file(
        service, r"folder\reliability.md", b"A " + b"reliable system " * 12
    )

    stored_document = service.list_documents()[0]
    stored_chunks = service.get_chunks(result["id"])
    vector_records = collection.get(
        where={"document_id": result["id"]}, include=["metadatas"]
    )

    assert stored_document["document_name"] == "reliability.md"
    assert stored_document["file_type"] == "md"
    assert stored_document["uploaded_at"] == result["uploaded_at"]
    assert stored_document["chunk_count"] == result["chunk_count"]
    assert [chunk["chunk_index"] for chunk in stored_chunks] == list(
        range(result["chunk_count"])
    )
    assert all(chunk["page_number"] is None for chunk in stored_chunks)
    assert all(chunk["uploaded_at"] == result["uploaded_at"] for chunk in stored_chunks)
    assert len(vector_records["ids"]) == result["chunk_count"]
    assert vector_records["metadatas"][0]["document_name"] == "reliability.md"
    assert vector_records["metadatas"][0]["chunk_index"] == 0
    assert "page_number" not in vector_records["metadatas"][0]


def test_unsupported_file_type_is_rejected(ingestion, upload_file):
    service, _ = ingestion

    with pytest.raises(UnsupportedFileTypeError):
        upload_file(service, "script.py", b"print('not supported')")


def test_empty_and_unreadable_files_are_rejected(ingestion, upload_file):
    service, _ = ingestion

    with pytest.raises(DocumentIngestionError, match="empty"):
        upload_file(service, "empty.txt", b"")
    with pytest.raises(DocumentIngestionError, match="No readable text"):
        upload_file(service, "blank.txt", b" \n\t ")
    with pytest.raises(DocumentIngestionError, match="damaged"):
        upload_file(service, "broken.pdf", b"not a pdf")
    with pytest.raises(DocumentIngestionError, match="valid UTF-8 or JSON"):
        upload_file(service, "broken.json", b"{broken json")
    with pytest.raises(DocumentIngestionError, match="valid UTF-8 or JSON"):
        upload_file(service, "not-utf8.txt", b"\xff\xfe")


def test_file_size_limit_is_enforced(ingestion, upload_file):
    service, _ = ingestion
    service.max_file_size_bytes = 4

    with pytest.raises(DocumentIngestionError, match="size limit"):
        upload_file(service, "large.txt", b"12345")


def test_duplicate_content_is_not_indexed_twice(ingestion, upload_file):
    service, collection = ingestion
    content = b"The same document should only be indexed once."
    first = upload_file(service, "first.txt", content)

    with pytest.raises(DuplicateDocumentError):
        upload_file(service, "renamed-copy.txt", content)

    assert len(service.list_documents()) == 1
    assert collection.count() == first["chunk_count"]


def test_chroma_retrieves_uploaded_chunks(ingestion, upload_file):
    service, collection = ingestion
    result = upload_file(
        service,
        "safety.txt",
        b"Validate agent tools and restrict consequential actions.",
    )

    found = collection.query(
        query_embeddings=[embed_text("validate agent tools")], n_results=1
    )
    assert found["ids"][0][0] == f"{result['id']}:0"


def test_remove_deletes_document_chunks_from_sqlite_and_chroma(ingestion, upload_file):
    service, collection = ingestion
    result = upload_file(service, "remove.txt", b"Remove this uploaded document.")

    assert service.remove(result["id"])
    assert service.list_documents() == []
    assert service.get_chunks(result["id"]) == []
    assert collection.count() == 0
    assert not service.remove(result["id"])


def test_database_persistence_is_isolated_from_demo_data(ingestion, upload_file):
    service, _ = ingestion
    result = upload_file(service, "persist.txt", b"Persist uploaded chunk metadata.")
    reloaded = DocumentIngestionService(
        Path(service.database_path), service.collection, chunk_size=80, chunk_overlap=10
    )

    assert reloaded.list_documents()[0]["id"] == result["id"]
    assert reloaded.get_chunks(result["id"])[0]["content"] == (
        "Persist uploaded chunk metadata."
    )
