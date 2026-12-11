"""Evaluation, citation, hallucination, and dashboard tests."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from src.citation_evaluation import evaluate_citations
from src.database import initialize_database, load_demo_documents
from src.demo_answer_provider import DemoGroundedAnswerProvider
from src.evaluation_dataset import load_evaluation_dataset
from src.evaluation_report import evaluation_report_json
from src.evaluation_runner import EvaluationRunner
from src.evaluation_scores import calculate_evaluation_scores
from src.evidence_coverage import evaluate_evidence_coverage
from src.rag_pipeline import REFUSAL_ANSWER, RAGPipeline
from src.retrieval import RetrievalService
from src.unsupported_claims import detect_unsupported_claims
from src.vector_store import build_collection

DATASET = Path(__file__).parents[1] / "sample_data" / "rag_evaluation_cases.json"


@pytest.fixture
def evaluation_lab(tmp_path):
    database_path = tmp_path / "evaluation.sqlite3"
    initialize_database(database_path)
    collection = build_collection(
        load_demo_documents(database_path), tmp_path / "evaluation-vectors"
    )
    pipeline = RAGPipeline(RetrievalService(collection), DemoGroundedAnswerProvider())
    return database_path, collection, pipeline


def one_case_dataset(path):
    path.write_text(
        json.dumps(
            {
                "dataset_name": "single-case",
                "cases": [
                    {
                        "case_id": "reliability",
                        "question": "What defines reliable AI systems?",
                        "expected_answer_points": [
                            "Reliable AI systems are measured against clear expectations."
                        ],
                        "expected_sources": ["reliability-basics"],
                        "should_refuse": False,
                        "minimum_relevance_score": 0.15,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_dataset_loads_twelve_valid_cases():
    dataset = load_evaluation_dataset(DATASET)
    assert len(dataset.cases) == 12
    assert all(case.question and case.case_id for case in dataset.cases)
    assert all(0 <= case.minimum_relevance_score <= 1 for case in dataset.cases)


def test_correct_answers_and_citations_are_measured(evaluation_lab):
    _, _, pipeline = evaluation_lab
    case = load_evaluation_dataset(DATASET).cases[0]
    response = pipeline.answer(case.question)

    assert response.refusal_reason is None
    assert response.citations
    assert evaluate_citations(response)["score"] == 1.0
    assert evaluate_evidence_coverage(case, response)["score"] == 1.0


def test_missing_citations_fail(evaluation_lab):
    _, _, pipeline = evaluation_lab
    response = pipeline.answer("What defines reliable AI systems?")
    response = replace(
        response,
        answer=response.answer.replace("[C1]", ""),
        citations=[],
    )
    assert evaluate_citations(response)["score"] == 0.0


def test_unsupported_claim_is_flagged_for_human_review(evaluation_lab):
    _, _, pipeline = evaluation_lab
    response = pipeline.answer("Limit agent tools and keep a human in control")
    response = replace(
        response,
        answer=response.answer + "\nCats can fly without support. [C1]",
    )

    result = detect_unsupported_claims(response)

    assert result["hallucination_detected"]
    assert result["review_status"] == "human_review"
    assert result["unsupported_claims"][0]["missing_evidence"]


def test_refusal_is_not_a_hallucination(evaluation_lab):
    _, _, pipeline = evaluation_lab
    response = pipeline.answer("What is the capital of Iceland?")

    result = detect_unsupported_claims(response)

    assert response.refusal_reason
    assert result["hallucination_detected"] is False
    assert result["review_status"] == "refused"


def test_incorrect_answer_fails_with_explanation(evaluation_lab, tmp_path):
    _, _, pipeline = evaluation_lab
    original = pipeline.answer("What defines reliable AI systems?")
    incorrect = replace(
        original,
        answer="Demo grounded response.\n\nPenguins live on the moon. [C1]",
    )

    class IncorrectPipeline:
        def answer(self, question, *, top_k):
            return incorrect

    report = EvaluationRunner(
        IncorrectPipeline(), one_case_dataset(tmp_path / "incorrect.json")
    ).run()
    result = report["cases"][0]

    assert not result["passed"]
    assert result["hallucination"]["hallucination_detected"]
    assert result["failure_reasons"]


def test_incorrect_refusal_fails(evaluation_lab, tmp_path):
    _, _, pipeline = evaluation_lab
    original = pipeline.answer("What defines reliable AI systems?")
    refusal = replace(
        original,
        answer=REFUSAL_ANSWER,
        citations=[],
        confidence=None,
        refusal_reason="insufficient evidence",
    )

    class IncorrectRefusalPipeline:
        def answer(self, question, *, top_k):
            return refusal

    result = EvaluationRunner(
        IncorrectRefusalPipeline(), one_case_dataset(tmp_path / "refusal.json")
    ).run()["cases"][0]
    assert not result["refusal_correct"]
    assert not result["passed"]


def test_correct_refusal_behavior_in_demo_cases(evaluation_lab):
    _, _, pipeline = evaluation_lab
    report = EvaluationRunner(pipeline, DATASET).run()
    refusal_cases = [case for case in report["cases"] if case["should_refuse"]]

    assert len(refusal_cases) == 3
    assert all(case["refusal_correct"] and case["passed"] for case in refusal_cases)
    assert all(
        not case["hallucination"]["hallucination_detected"] for case in refusal_cases
    )


def test_score_calculation_uses_fixed_weights():
    result = {
        "retrieval": {"score": 0.5},
        "citations_evaluation": {"score": 0.5},
        "evidence_coverage": {"score": 0.5},
        "refusal_correct": False,
        "hallucination": {"hallucination_detected": True},
        "confidence_behavior": {"passed": False},
        "latency_ms": 10,
        "retrieved_chunk_count": 2,
    }
    scores = calculate_evaluation_scores([result])
    assert scores["overall_score"] == 0.275
    assert scores["average_latency_ms"] == 10
    assert scores["total_retrieved_chunks"] == 2


def test_report_serialization_is_reproducible(evaluation_lab):
    _, _, pipeline = evaluation_lab

    class FixedLatencyPipeline:
        def answer(self, question, *, top_k):
            return replace(pipeline.answer(question, top_k=top_k), latency_ms=17)

    runner = EvaluationRunner(FixedLatencyPipeline(), DATASET)
    assert evaluation_report_json(runner.run()) == evaluation_report_json(runner.run())


def test_low_confidence_answer_requires_human_review():
    from src.rag_models import Citation, RAGResponse

    evidence = "An evidence-based statement."
    citation = Citation(
        citation_id="C1",
        document_id="low-score",
        document_name="low-score.txt",
        source_type="uploaded",
        page_number=None,
        chunk_index=0,
        record_id="low-score:0",
        excerpt=evidence,
        similarity=0.1,
    )
    chunk = {
        "record_id": citation.record_id,
        "document_id": citation.document_id,
        "matching_text": evidence,
    }
    response = RAGResponse(
        question="question",
        answer="Demo grounded response.\n\nAn evidence-based statement. [C1]",
        response_mode="Demo grounded response",
        confidence=0.1,
        citations=[citation],
        retrieved_chunks=[chunk],
    )
    result = detect_unsupported_claims(response, minimum_confidence=0.15)
    assert not result["hallucination_detected"]
    assert result["low_confidence"]
    assert result["requires_human_review"]
    assert result["review_status"] == "human_review"


def test_streamlit_app_test_renders_and_runs_evaluation_dashboard():
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=90)

    assert not app.exception
    assert any(element.value == "Evaluation Dashboard" for element in app.header)
    next(button for button in app.button if button.label == "Run evaluation").click()
    app.run(timeout=90)

    assert not app.exception
    assert any(metric.label == "Total test cases" for metric in app.metric)
    assert any(metric.label == "Passed tests" for metric in app.metric)
    assert any(metric.label == "Failed tests" for metric in app.metric)
    assert any(
        metric.label == "Overall score · 12 curated cases" for metric in app.metric
    )
    assert any(metric.label == "Retrieval score" for metric in app.metric)
    assert any(metric.label == "Citation score" for metric in app.metric)
    assert any(metric.label == "Evidence-coverage score" for metric in app.metric)
    assert any(metric.label == "Refusal accuracy" for metric in app.metric)
    assert any(
        button.label == "Download JSON evaluation report"
        for button in app.get("download_button")
    )
    assert any("unsupported_current_price" in item.label for item in app.expander)
