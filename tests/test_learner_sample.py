"""Tests for the official sample document and guided learner path."""

import sqlite3
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.demo_answer_provider import DemoGroundedAnswerProvider
from src.document_ingestion import DocumentIngestionService
from src.learner_sample import (
    SAMPLE_DOCUMENT_FILENAME,
    SAMPLE_DOCUMENT_PATH,
    SAMPLE_QUESTION_OPTIONS,
    SUPPORTED_SAMPLE_QUESTIONS,
    UNSUPPORTED_SAMPLE_QUESTION,
    ensure_official_sample,
    find_official_sample,
    is_official_sample_content,
    load_sample_bytes,
)
from src.rag_pipeline import RAGPipeline
from src.retrieval import RetrievalService
from src.vector_store import build_collection


@pytest.fixture
def sample_workspace(tmp_path):
    database_path = tmp_path / "sample-workspace.sqlite3"
    collection = build_collection([], tmp_path / "sample-chroma")
    service = DocumentIngestionService(database_path, collection)
    return service, collection, database_path


def test_official_sample_file_exists_and_contains_required_topics():
    content = SAMPLE_DOCUMENT_PATH.read_text(encoding="utf-8").casefold()

    assert SAMPLE_DOCUMENT_PATH.name == SAMPLE_DOCUMENT_FILENAME
    for topic in (
        "retrieval-augmented generation",
        "retrieves relevant",
        "citations identify",
        "should refuse",
        "prompt injection",
        "agent workflow",
        "evaluation compares",
        "human review",
        "observability",
    ):
        assert topic in content


def test_official_sample_uses_normal_ingestion_and_is_duplicate_safe(sample_workspace):
    service, collection, database_path = sample_workspace
    first, created = ensure_official_sample(service)

    second, created_again = ensure_official_sample(service)

    assert created is True
    assert created_again is False
    assert first["id"] == second["id"]
    assert first["document_name"] == SAMPLE_DOCUMENT_FILENAME
    assert first["chunk_count"] > 1
    assert len(service.list_documents()) == 1
    assert collection.count() == first["chunk_count"]
    with sqlite3.connect(database_path) as connection:
        assert (
            connection.execute("SELECT COUNT(*) FROM ingested_documents").fetchone()[0]
            == 1
        )
        assert (
            connection.execute("SELECT COUNT(*) FROM document_chunks").fetchone()[0]
            == first["chunk_count"]
        )


def test_downloaded_copy_is_recognized_by_content_hash(sample_workspace):
    service, collection, _ = sample_workspace
    downloaded_copy = load_sample_bytes()

    assert is_official_sample_content(downloaded_copy)
    service.ingest("renamed-download.md", downloaded_copy)

    assert find_official_sample(service)["document_name"] == "renamed-download.md"
    assert len(service.list_documents()) == 1
    assert collection.count() > 0


@pytest.mark.parametrize("question", SUPPORTED_SAMPLE_QUESTIONS)
def test_guided_supported_questions_answer_from_ingested_sample(
    sample_workspace, question
):
    service, collection, _ = sample_workspace
    ensure_official_sample(service)
    pipeline = RAGPipeline(RetrievalService(collection), DemoGroundedAnswerProvider())

    response = pipeline.answer(question)

    assert response.refusal_reason is None
    assert response.citations
    assert response.citations[0].document_name == SAMPLE_DOCUMENT_FILENAME


def test_unsupported_guided_question_refuses(sample_workspace):
    service, collection, _ = sample_workspace
    ensure_official_sample(service)
    response = RAGPipeline(
        RetrievalService(collection), DemoGroundedAnswerProvider()
    ).answer(UNSUPPORTED_SAMPLE_QUESTION)

    assert response.refusal_reason
    assert not response.citations


def test_reset_removes_active_sample_and_allows_reloading(sample_workspace):
    service, collection, _ = sample_workspace
    first, _ = ensure_official_sample(service)

    assert service.remove(first["id"])
    assert find_official_sample(service) is None
    assert collection.count() == 0

    reloaded, created = ensure_official_sample(service)
    assert created is True
    assert reloaded["id"] == first["id"]
    assert find_official_sample(service) is not None


def test_streamlit_sample_controls_and_questions_render(tmp_path, monkeypatch):
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=60)

    assert not app.exception
    assert any(item.label == "Start with sample" for item in app.button)
    assert any(
        item.label == "Download sample document" for item in app.get("download_button")
    )
    assert any(item.label == "Choose documents" for item in app.file_uploader)
    assert not any(item.label == "Choose a sample question" for item in app.selectbox)


def test_streamlit_preload_button_indexes_sample_and_opens_question_picker(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=60)
    next(item for item in app.button if item.label == "Start with sample").click()
    app.run(timeout=60)

    assert not app.exception
    assert any(
        "The preloaded sample is ready. Choose a question below to test it."
        in item.value
        for item in app.success
    )
    assert any(item.label == "Choose a sample question" for item in app.selectbox)
    question_picker = next(
        item for item in app.selectbox if item.label == "Choose a sample question"
    )
    assert all(option in question_picker.options for option in SAMPLE_QUESTION_OPTIONS)
    assert any("Unsupported example:" in option for option in question_picker.options)


def test_streamlit_preload_twice_does_not_duplicate_chunks(tmp_path, monkeypatch):
    data_directory = tmp_path / "app-data"
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(data_directory))
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=60)
    button = next(item for item in app.button if item.label == "Start with sample")
    button.click()
    app.run(timeout=60)
    app.run(timeout=60)
    first_count = next(
        item.value for item in app.caption if item.value.startswith("Indexed records:")
    )
    next(item for item in app.button if item.label == "Start with sample").click()
    app.run(timeout=60)

    with sqlite3.connect(data_directory / "learning_lab.sqlite3") as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM ingested_documents"
        ).fetchone()[0]
    assert count == 1
    assert any("already available" in item.value for item in app.success)
    assert (
        next(
            item.value
            for item in app.caption
            if item.value.startswith("Indexed records:")
        )
        == first_count
    )


def test_streamlit_manual_upload_of_download_is_recognized_and_not_duplicated(
    tmp_path, monkeypatch
):
    data_directory = tmp_path / "app-data"
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(data_directory))
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=60)
    app.file_uploader[0].upload(
        SAMPLE_DOCUMENT_FILENAME, load_sample_bytes(), "text/markdown"
    )
    app.run(timeout=60)
    next(
        item for item in app.button if item.label == "Index uploaded documents"
    ).click()
    app.run(timeout=60)

    with sqlite3.connect(data_directory / "learning_lab.sqlite3") as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM ingested_documents"
        ).fetchone()[0]
    assert count == 1
    assert any(
        "official learner sample was recognized and indexed" in item.value.lower()
        for item in app.success
    )
    assert any(item.label == "Choose a sample question" for item in app.selectbox)
    assert any("Official learner sample" in item.value for item in app.caption)


def test_uploading_sample_after_preload_keeps_one_indexed_copy(tmp_path, monkeypatch):
    data_directory = tmp_path / "app-data"
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(data_directory))
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=60)
    next(item for item in app.button if item.label == "Start with sample").click()
    app.run(timeout=60)
    app.file_uploader[0].upload(
        SAMPLE_DOCUMENT_FILENAME, load_sample_bytes(), "text/markdown"
    )
    app.run(timeout=60)
    next(
        item for item in app.button if item.label == "Index uploaded documents"
    ).click()
    app.run(timeout=60)

    with sqlite3.connect(data_directory / "learning_lab.sqlite3") as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM ingested_documents"
        ).fetchone()[0]
    assert count == 1
    assert any("already available" in item.value for item in app.success)
    assert any(item.label == "Choose a sample question" for item in app.selectbox)


def test_streamlit_reset_removes_sample_and_allows_preloading_again(
    tmp_path, monkeypatch
):
    data_directory = tmp_path / "app-data"
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(data_directory))
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=60)
    next(item for item in app.button if item.label == "Start with sample").click()
    app.run(timeout=60)

    next(
        item
        for item in app.checkbox
        if item.label.startswith("I understand this removes this session")
    ).set_value(True)
    app.run(timeout=60)
    next(item for item in app.button if item.label == "Reset demo workspace").click()
    app.run(timeout=60)

    with sqlite3.connect(data_directory / "learning_lab.sqlite3") as connection:
        assert (
            connection.execute("SELECT COUNT(*) FROM ingested_documents").fetchone()[0]
            == 0
        )
    assert not any(item.label == "Choose a sample question" for item in app.selectbox)
    assert SAMPLE_DOCUMENT_PATH.is_file()

    next(item for item in app.button if item.label == "Start with sample").click()
    app.run(timeout=60)
    with sqlite3.connect(data_directory / "learning_lab.sqlite3") as connection:
        assert (
            connection.execute("SELECT COUNT(*) FROM ingested_documents").fetchone()[0]
            == 1
        )
    assert any(item.label == "Choose a sample question" for item in app.selectbox)


def test_streamlit_question_selection_fills_editable_question_field(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=60)
    next(item for item in app.button if item.label == "Start with sample").click()
    app.run(timeout=60)
    picker = next(
        item for item in app.selectbox if item.label == "Choose a sample question"
    )
    picker.select(SUPPORTED_SAMPLE_QUESTIONS[0])
    app.run(timeout=60)

    question = next(item for item in app.text_input if item.label == "Question")
    assert question.value == SUPPORTED_SAMPLE_QUESTIONS[0]
    question.set_value("Can I edit this sample question?")
    app.run(timeout=60)
    assert next(item for item in app.text_input if item.label == "Question").value == (
        "Can I edit this sample question?"
    )


def test_streamlit_unsupported_selection_populates_population_question(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=60)
    next(item for item in app.button if item.label == "Start with sample").click()
    app.run(timeout=60)
    picker = next(
        item for item in app.selectbox if item.label == "Choose a sample question"
    )
    unsupported_label = next(
        option
        for option in SAMPLE_QUESTION_OPTIONS
        if option.startswith("Unsupported example:")
    )
    picker.select(unsupported_label)
    app.run(timeout=60)

    assert next(item for item in app.text_input if item.label == "Question").value == (
        UNSUPPORTED_SAMPLE_QUESTION
    )
