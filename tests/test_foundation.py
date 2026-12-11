"""Foundation tests for the SQLite demo and deterministic vector indexing."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.database import initialize_database, load_demo_documents
from src.vector_store import build_collection, embed_text


def test_database_seeds_demo_documents_once(tmp_path):
    database_path = tmp_path / "demo.sqlite3"
    initialize_database(database_path)
    initialize_database(database_path)

    documents = load_demo_documents(database_path)
    assert len(documents) == 3
    assert documents[0]["id"] == "agent-safety"
    assert all(document["content"] for document in documents)


def test_vector_collection_indexes_and_retrieves_documents(tmp_path):
    documents = [
        {"id": "one", "title": "Safety", "content": "Validate agent tools for safety."},
        {"id": "two", "title": "Gardening", "content": "Water plants in the garden."},
    ]
    collection = build_collection(documents, tmp_path / "chroma")

    result = collection.query(
        query_embeddings=[embed_text("agent tools safety")], n_results=1
    )
    assert collection.count() == 2
    assert result["ids"][0][0] == "one"


def test_demo_embeddings_are_deterministic_and_normalized():
    first = embed_text("Grounded retrieval uses source passages")
    second = embed_text("Grounded retrieval uses source passages")

    assert first == second
    assert len(first) == 128
    assert abs(sum(value * value for value in first) ** 0.5 - 1.0) < 1e-9


def test_streamlit_home_page_reports_healthy_demo_services(tmp_path, monkeypatch):
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=30)

    assert not app.exception
    assert any("Application is running" in element.value for element in app.success)
    assert [(metric.label, metric.value) for metric in list(app.metric)[:2]] == [
        ("SQLite demo documents", "3"),
        ("Vector index", "Ready"),
    ]
    assert any(metric.label == "Total workflow runs" for metric in app.metric)
    assert len(app.get("file_uploader")) == 1
    assert any(button.label == "Index uploaded documents" for button in app.button)
    assert any(element.value == "Indexed documents" for element in app.subheader)
    assert not app.error
