"""Retrieval tests with isolated SQLite databases and Chroma collections."""

from pathlib import Path

import pytest

from src.database import initialize_database, load_demo_documents
from src.document_ingestion import DocumentIngestionService
from src.retrieval import RetrievalService, embed_query, format_similarity
from src.vector_store import build_collection, embed_text


@pytest.fixture
def demo_retrieval(tmp_path):
    database_path = tmp_path / "retrieval.sqlite3"
    initialize_database(database_path)
    collection = build_collection(
        load_demo_documents(database_path), tmp_path / "demo-vectors"
    )
    return database_path, collection, RetrievalService(collection)


def test_query_embedding_reuses_deterministic_demo_embeddings():
    query = "How should agents safely use tools?"

    assert embed_query(query) == embed_text(query)
    assert embed_query(query) == embed_query(query)


def test_search_returns_demo_documents_with_source_metadata(demo_retrieval):
    _, _, retrieval = demo_retrieval

    results = retrieval.search("Limit agent tools and keep a human in control")

    assert results
    match = results[0]
    assert match["document_id"] == "agent-safety"
    assert match["document_name"] == "Agent safety"
    assert match["source_type"] == "demo"
    assert match["file_type"] == "demo"
    assert match["matching_text"]
    assert match["chunk_index"] == 0
    assert match["page_number"] is None
    assert isinstance(match["similarity"], float)
    assert isinstance(match["distance"], float)


def test_search_finds_uploaded_document_chunks(demo_retrieval):
    database_path, collection, retrieval = demo_retrieval
    service = DocumentIngestionService(database_path, collection)
    document = service.ingest(
        "telemetry.txt",
        b"Unique telemetry sentinel tracks retries and retrieval latency.",
    )

    results = retrieval.search(
        "Unique telemetry sentinel tracks retries and retrieval latency", top_k=1
    )

    assert results[0]["document_id"] == document["id"]
    assert results[0]["document_name"] == "telemetry.txt"
    assert results[0]["source_type"] == "uploaded"
    assert results[0]["file_type"] == "txt"


def test_top_k_limits_number_of_results(tmp_path):
    database_path = tmp_path / "top-k.sqlite3"
    initialize_database(database_path)
    content = "Reliability retrieval observability signals are measured consistently."
    collection = build_collection(
        [
            {"id": f"doc-{index}", "title": f"Document {index}", "content": content}
            for index in range(4)
        ],
        tmp_path / "top-k-vectors",
    )
    retrieval = RetrievalService(collection)

    assert len(retrieval.search("reliability retrieval observability", top_k=2)) == 2
    assert len(retrieval.search("reliability retrieval observability", top_k=3)) == 3
    with pytest.raises(ValueError, match="top_k"):
        retrieval.search("reliability", top_k=0)


def test_document_filter_limits_results_to_selected_source(demo_retrieval):
    _, _, retrieval = demo_retrieval

    results = retrieval.search(
        "Limit agent tools and keep a human in control",
        document_id="agent-safety",
        top_k=5,
    )
    assert results
    assert all(result["document_id"] == "agent-safety" for result in results)


def test_similarity_score_formatting():
    assert format_similarity(0.876543) == "0.877"
    assert format_similarity(0.0) == "0.000"


def test_empty_queries_and_empty_vector_stores_are_safe(tmp_path, demo_retrieval):
    _, _, retrieval = demo_retrieval
    empty_collection = build_collection([], tmp_path / "empty-vectors")
    empty_retrieval = RetrievalService(empty_collection)

    assert retrieval.search("") == []
    assert retrieval.search("   ") == []
    assert empty_retrieval.search("agent reliability") == []


def test_demo_and_uploaded_documents_are_searchable_together(demo_retrieval):
    database_path, collection, retrieval = demo_retrieval
    demo_text = next(
        document["content"]
        for document in load_demo_documents(database_path)
        if document["id"] == "retrieval-grounding"
    )
    upload = DocumentIngestionService(database_path, collection).ingest(
        "retrieval-notes.txt", (demo_text + " Uploaded retrieval notes.").encode()
    )

    results = retrieval.search(demo_text, top_k=10)
    result_ids = {result["document_id"] for result in results}

    assert "retrieval-grounding" in result_ids
    assert upload["id"] in result_ids
    assert {result["source_type"] for result in results} >= {"demo", "uploaded"}


def test_document_options_include_demo_and_uploaded_sources(demo_retrieval):
    database_path, collection, retrieval = demo_retrieval
    uploaded = DocumentIngestionService(database_path, collection).ingest(
        "notes.md", b"A searchable uploaded reliability note."
    )

    sources = retrieval.list_sources()

    assert any(source["document_id"] == "agent-safety" for source in sources)
    assert any(source["document_id"] == uploaded["id"] for source in sources)


def test_legacy_uploaded_vector_metadata_is_still_identified_as_uploaded(tmp_path):
    collection = build_collection([], tmp_path / "legacy-vectors")
    legacy_text = "Legacy uploaded reliability document."
    collection.upsert(
        ids=["legacy-upload:0"],
        documents=[legacy_text],
        metadatas=[
            {
                "document_id": "legacy-upload",
                "document_name": "legacy.txt",
                "file_type": "txt",
                "chunk_index": 0,
            }
        ],
        embeddings=[embed_text(legacy_text)],
    )

    results = RetrievalService(collection).search(legacy_text)

    assert results[0]["source_type"] == "uploaded"


def test_streamlit_app_renders_retrieval_explorer():
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=45)

    assert not app.exception
    explorer = next(
        item for item in app.expander if item.label == "Explore demo similarity search"
    )
    assert any(element.value == "Demo similarity search" for element in explorer.header)
    assert any(element.label == "Search query" for element in explorer.text_input)
    assert any(element.label == "Top-k results" for element in explorer.slider)
    assert any(
        element.label == "Optional document filter" for element in explorer.selectbox
    )
    assert any(button.label == "Search documents" for button in explorer.button)
    assert any(
        "deterministic token-hash vectors" in element.value
        for element in explorer.caption
    )


def test_streamlit_retrieval_search_renders_source_card():
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=45)
    explorer = next(
        item for item in app.expander if item.label == "Explore demo similarity search"
    )
    next(
        item for item in explorer.text_input if item.label == "Search query"
    ).set_value("Limit agent tools and keep a human in control")
    next(
        button for button in explorer.button if button.label == "Search documents"
    ).click()
    app.run(timeout=45)

    assert not app.exception
    explorer = next(
        item for item in app.expander if item.label == "Explore demo similarity search"
    )
    assert any(
        element.label.startswith("Agent safety") for element in explorer.expander
    )
    assert any("Cosine similarity" in element.value for element in explorer.caption)
