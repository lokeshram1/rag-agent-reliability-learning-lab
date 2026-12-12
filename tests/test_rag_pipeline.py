"""Grounded RAG pipeline tests using isolated demo data and Chroma stores."""

from pathlib import Path

import pymupdf
import pytest

from src.answer_provider import AnswerProvider
from src.database import initialize_database, load_demo_documents
from src.demo_answer_provider import DemoGroundedAnswerProvider
from src.document_ingestion import DocumentIngestionService
from src.learner_sample import SUPPORTED_SAMPLE_QUESTIONS
from src.rag_models import AnswerStatement
from src.rag_pipeline import RAGPipeline
from src.retrieval import RetrievalService
from src.vector_store import build_collection


@pytest.fixture
def rag_lab(tmp_path):
    database_path = tmp_path / "rag.sqlite3"
    initialize_database(database_path)
    collection = build_collection(
        load_demo_documents(database_path), tmp_path / "rag-vectors"
    )
    retrieval = RetrievalService(collection)
    return (
        database_path,
        collection,
        RAGPipeline(retrieval, DemoGroundedAnswerProvider()),
    )


def make_pdf(text: str) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    contents = document.tobytes()
    document.close()
    return contents


def test_successful_demo_answer_has_citations_and_response_mode(rag_lab):
    _, _, pipeline = rag_lab

    response = pipeline.answer("Limit agent tools and keep a human in control")

    assert response.refusal_reason is None
    assert response.response_mode == "Demo grounded response"
    assert response.answer.startswith("Demo grounded response.")
    assert "[C1]" in response.answer
    assert response.citations
    assert response.confidence is not None
    assert 0 <= response.confidence <= 1
    assert response.latency_ms >= 0


def test_citation_creation_and_source_metadata(rag_lab):
    _, _, pipeline = rag_lab

    response = pipeline.answer("Limit agent tools and keep a human in control")
    citation = response.citations[0]

    assert citation.citation_id == "C1"
    assert citation.document_id == "agent-safety"
    assert citation.document_name == "Agent safety"
    assert citation.source_type == "demo"
    assert citation.page_number is None
    assert citation.chunk_index == 0
    assert citation.excerpt in [
        chunk["matching_text"] for chunk in response.retrieved_chunks
    ]
    assert f"[{citation.citation_id}]" in response.answer


def test_pdf_citation_preserves_page_metadata(rag_lab):
    database_path, collection, pipeline = rag_lab
    DocumentIngestionService(database_path, collection).ingest(
        "evaluation.pdf", make_pdf("Reliability teams record clear evaluation results.")
    )

    response = pipeline.answer("What do reliability teams record?")

    assert response.refusal_reason is None
    assert any(citation.page_number == 1 for citation in response.citations)
    assert any(
        citation.document_name == "evaluation.pdf" for citation in response.citations
    )


def test_question_with_no_relevant_evidence_is_refused(rag_lab):
    _, _, pipeline = rag_lab

    response = pipeline.answer("Where can I buy a dragon?")

    assert response.refusal_reason
    assert response.answer == "I can’t answer from the indexed evidence."
    assert response.citations == []


def test_empty_question_is_refused_without_retrieval(rag_lab):
    _, _, pipeline = rag_lab

    response = pipeline.answer("   ")

    assert response.question == ""
    assert response.refusal_reason.startswith("Enter a question")
    assert response.retrieved_chunks == []
    assert response.confidence is None


def test_low_confidence_evidence_causes_refusal():
    class LowScoreRetrieval:
        def search(self, question, *, top_k, document_id):
            return [
                {
                    "record_id": "weak:0",
                    "document_id": "weak",
                    "document_name": "weak.txt",
                    "source_type": "uploaded",
                    "file_type": "txt",
                    "page_number": None,
                    "chunk_index": 0,
                    "matching_text": "Agent tools require careful validation.",
                    "similarity": 0.1,
                }
            ]

    pipeline = RAGPipeline(LowScoreRetrieval(), DemoGroundedAnswerProvider())
    response = pipeline.answer("How should agent tools be validated?")

    assert response.refusal_reason
    assert "too weak" in response.refusal_reason
    assert response.confidence == 0.1
    assert response.citations == []


def test_uploaded_document_can_ground_an_answer(rag_lab):
    database_path, collection, pipeline = rag_lab
    uploaded = DocumentIngestionService(database_path, collection).ingest(
        "observability.txt",
        b"Observability records request latency and retry failures for every agent run.",
    )

    response = pipeline.answer("What does observability record for each agent run?")

    assert response.refusal_reason is None
    assert any(
        citation.document_id == uploaded["id"] for citation in response.citations
    )
    assert "Observability records request latency" in response.answer


def test_document_filter_is_applied_to_rag_retrieval(rag_lab):
    database_path, collection, pipeline = rag_lab
    ingestion = DocumentIngestionService(database_path, collection)
    first = ingestion.ingest(
        "first.txt", b"Retries and latency are recorded for agent runs."
    )
    second = ingestion.ingest(
        "second.txt", b"Watering schedules help garden plants grow."
    )

    response = pipeline.answer(
        "What is recorded for agent runs?", document_id=first["id"]
    )

    assert response.refusal_reason is None
    assert response.citations
    assert all(citation.document_id == first["id"] for citation in response.citations)
    assert second["id"] not in {citation.document_id for citation in response.citations}


def test_top_k_limits_retrieved_context(tmp_path):
    database_path = tmp_path / "top-k.sqlite3"
    initialize_database(database_path)
    text = "Reliability retrieval observability records are measured consistently."
    collection = build_collection(
        [
            {"id": f"top-k-{index}", "title": f"Result {index}", "content": text}
            for index in range(4)
        ],
        tmp_path / "top-k-vectors",
    )
    pipeline = RAGPipeline(RetrievalService(collection), DemoGroundedAnswerProvider())

    response = pipeline.answer("reliability retrieval observability", top_k=2)

    assert len(response.retrieved_chunks) == 2


def test_provider_never_adds_unsupported_claims(rag_lab):
    _, _, pipeline = rag_lab
    response = pipeline.answer("Limit agent tools and keep a human in control")

    factual_lines = [
        line
        for line in response.answer.splitlines()
        if line and not line.startswith("Demo grounded response.")
    ]
    source_text = " ".join(
        chunk["matching_text"] for chunk in response.retrieved_chunks
    )
    assert factual_lines
    assert all(
        line.rsplit(" [C", maxsplit=1)[0] in source_text for line in factual_lines
    )
    assert all("[C" in line for line in factual_lines)


def test_provider_interface_and_verbatim_behavior():
    provider = DemoGroundedAnswerProvider()
    chunk = {
        "record_id": "source:0",
        "matching_text": "Validate tool inputs before taking consequential actions.",
        "similarity": 0.9,
    }

    assert isinstance(provider, AnswerProvider)
    statements = provider.generate("How should tool inputs be validated?", [chunk])
    assert statements
    assert all(isinstance(statement, AnswerStatement) for statement in statements)
    assert all(statement.text in chunk["matching_text"] for statement in statements)
    assert all(statement.source_record_id == "source:0" for statement in statements)


def test_app_test_renders_grounded_rag_chat_interface(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)

    assert not app.exception
    assert any(element.value == "Grounded RAG Chat" for element in app.header)
    assert any(element.label == "Question" for element in app.text_input)
    advanced = next(
        item for item in app.expander if item.label == "Advanced answer options"
    )
    assert any(element.label == "Retrieved passages" for element in advanced.slider)
    assert any(element.label == "Limit to a document" for element in advanced.selectbox)
    assert any(button.label == "Ask question" for button in app.button)
    assert any(
        "Deterministic educational demo" in element.value for element in app.info
    )
    assert any(item.label == "Start with sample" for item in app.button)
    assert not any(item.label == "Choose a sample question" for item in app.selectbox)


def test_example_question_button_fills_question_input(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)
    next(item for item in app.button if item.label == "Start with sample").click()
    app.run(timeout=60)
    next(
        item for item in app.selectbox if item.label == "Choose a sample question"
    ).select(SUPPORTED_SAMPLE_QUESTIONS[0])
    app.run(timeout=60)

    assert not app.exception
    assert (
        next(item for item in app.text_input if item.label == "Question").value
        == SUPPORTED_SAMPLE_QUESTIONS[0]
    )


def test_app_test_asks_question_and_displays_citations(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)
    next(
        element for element in app.text_input if element.label == "Question"
    ).set_value("Limit agent tools and keep a human in control")
    next(button for button in app.button if button.label == "Ask question").click()
    app.run(timeout=60)

    assert not app.exception
    assert any("Demo grounded response." in element.value for element in app.markdown)
    assert any(element.label.startswith("Citations (") for element in app.expander)
    assert any(
        element.label.startswith("Retrieved context (") for element in app.expander
    )
