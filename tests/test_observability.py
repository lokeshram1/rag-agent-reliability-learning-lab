"""Isolated SQLite observability and human-review lifecycle tests."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.agent_models import (
    AgentRunResult,
    ErrorDetails,
    FinalDecision,
    WorkflowStep,
    WorkflowTrace,
)
from src.observability import ObservabilityService


@pytest.fixture
def observer(tmp_path):
    return ObservabilityService(tmp_path / "isolated-observability.sqlite3")


def make_result(
    *,
    decision=FinalDecision.ANSWER,
    question="How is the workflow monitored?",
    answer="The workflow records step status and latency.",
    latency=25,
    confidence=0.8,
    error=None,
):
    return AgentRunResult(
        question=question,
        decision=decision,
        answer=answer,
        confidence=confidence,
        citations=[],
        retrieved_sources=[
            {
                "document_id": "doc-a",
                "document_name": "Guide",
                "source_type": "demo",
                "page_number": 2,
                "chunk_index": 1,
                "similarity": 0.8,
                "record_id": "doc-a:1",
                "matching_text": "private full chunk content must not be stored",
            }
        ],
        citation_verification={"passed": True, "explanation": "verified"},
        security_check={"passed": True, "attack_detected": False},
        human_review_reason="Evidence is borderline.",
        refusal_reason=None,
        error=error,
        trace=WorkflowTrace(
            steps=(
                WorkflowStep(
                    "retrieve_documents",
                    {"query": "full question"},
                    "full chunk",
                    "success",
                    7,
                ),
                WorkflowStep(
                    "generate_grounded_response", {}, "answer body", "success", 18
                ),
            ),
            total_execution_time_ms=latency,
            step_limit=11,
        ),
    )


def test_trace_and_step_persistence_excludes_step_payloads(observer):
    result = make_result()
    run_id = observer.record_workflow_run(result)

    details = observer.run_details(run_id)
    assert details["question_hash"]
    assert "question" not in details
    assert [step["step_name"] for step in details["steps"]] == [
        "retrieve_documents",
        "generate_grounded_response",
    ]
    assert details["steps"][0]["latency_ms"] == 7
    assert "full chunk" not in str(details)
    assert result.run_id == run_id


def test_privacy_safe_logging_hashes_questions_and_redacts_review_text(observer):
    result = make_result(
        decision=FinalDecision.HUMAN_REVIEW,
        question="Use api_key=abc123 and review this answer",
        answer="Proposed answer includes password=hunter2",
    )
    run_id = observer.record_workflow_run(result)
    details = observer.run_details(run_id)
    review = observer.pending_reviews()[0]

    assert "question" not in details
    assert "abc123" not in str(details)
    assert "hunter2" not in str(review)
    assert "[REDACTED]" in review["question"]
    assert "matching_text" not in str(review["retrieved_sources"])
    assert "full chunk content" not in str(review)


def test_run_summaries_decisions_and_latency_averages(observer):
    observer.record_workflow_run(make_result(latency=20, confidence=0.6))
    observer.record_workflow_run(
        make_result(decision=FinalDecision.REFUSE, latency=40, confidence=None)
    )
    observer.record_workflow_run(
        make_result(
            decision=FinalDecision.ERROR,
            latency=60,
            confidence=None,
            error=ErrorDetails("retrieval", "retrieve_documents", "safe error"),
        )
    )

    summary = observer.summary()
    assert summary["total_runs"] == 3
    assert summary["decision_counts"] == {
        "ANSWER": 1,
        "REFUSE": 1,
        "HUMAN_REVIEW": 0,
        "ERROR": 1,
    }
    assert summary["average_latency_ms"] == 40
    assert summary["average_confidence"] == 0.6
    assert summary["error_summary"] == [{"error_category": "retrieval", "count": 1}]


def test_clear_history_removes_runs_steps_and_reviews(observer):
    observer.record_workflow_run(make_result(decision=FinalDecision.HUMAN_REVIEW))
    assert observer.pending_reviews()

    observer.clear_history()

    assert observer.summary()["total_runs"] == 0
    assert observer.recent_runs() == []
    assert observer.pending_reviews() == []
    assert observer.review_history() == []


def test_human_review_request_created_only_for_review_route(observer):
    observer.record_workflow_run(make_result())
    assert observer.pending_reviews() == []

    result = make_result(decision=FinalDecision.HUMAN_REVIEW)
    observer.record_workflow_run(result)
    pending = observer.pending_reviews()
    assert len(pending) == 1
    assert pending[0]["run_id"] == result.run_id
    assert pending[0]["status"] == "pending"


@pytest.mark.parametrize("decision", ["APPROVE", "REJECT"])
def test_approve_and_reject_decisions_and_comments(observer, decision):
    observer.record_workflow_run(make_result(decision=FinalDecision.HUMAN_REVIEW))
    request = observer.pending_reviews()[0]

    observer.submit_review(
        request["request_id"], decision, comments="Reviewed; secret=xyz"
    )

    history = observer.review_history()
    assert history[0]["decision"] == decision
    assert history[0]["reviewer_label"] == "Demo-mode reviewer (identity unverified)"
    assert history[0]["comments"] == ["Reviewed; [REDACTED]"]
    assert observer.pending_reviews() == []
    assert observer.summary()["decision_counts"]["HUMAN_REVIEW"] == 1


def test_corrected_answer_decision_is_saved(observer):
    observer.record_workflow_run(make_result(decision=FinalDecision.HUMAN_REVIEW))
    request = observer.pending_reviews()[0]
    observer.submit_review(
        request["request_id"],
        "CORRECT",
        corrected_answer="Corrected, evidence-backed answer.",
        comments="Correction applied.",
    )

    history = observer.review_history()[0]
    assert history["decision"] == "CORRECT"
    assert history["corrected_answer"] == "Corrected, evidence-backed answer."
    assert history["comments"] == ["Correction applied."]


def test_correct_decision_requires_answer_and_completed_request_cannot_repeat(observer):
    observer.record_workflow_run(make_result(decision=FinalDecision.HUMAN_REVIEW))
    request_id = observer.pending_reviews()[0]["request_id"]
    with pytest.raises(ValueError, match="required"):
        observer.submit_review(request_id, "CORRECT")
    observer.submit_review(request_id, "APPROVE")
    with pytest.raises(ValueError, match="not found or is already complete"):
        observer.submit_review(request_id, "REJECT")


def test_streamlit_observability_and_review_sections_render(tmp_path, monkeypatch):
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)

    assert not app.exception
    headers = {element.value for element in app.header}
    assert "Observability Dashboard" in headers
    assert "Human Review Queue" in headers
    assert any(item.label.startswith("Run Details") for item in app.expander)
    assert any(metric.label == "Total workflow runs" for metric in app.metric)
    assert any("review actions" in message.value for message in app.caption)
    assert any("queue is empty" in element.value for element in app.info)
    assert any("No review decisions" in element.value for element in app.info)
    assert any(
        item.label
        == "I understand this removes uploaded documents and local run/review history"
        for item in app.checkbox
    )
    assert any(item.label == "Reset demo workspace" for item in app.button)


def test_streamlit_reset_clears_history_after_explicit_confirmation(
    tmp_path, monkeypatch
):
    data_directory = tmp_path / "app-data"
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(data_directory))
    store = ObservabilityService(data_directory / "observability.sqlite3")
    store.record_workflow_run(make_result(decision=FinalDecision.HUMAN_REVIEW))
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)

    checkbox = next(
        item
        for item in app.checkbox
        if item.label.startswith("I understand this removes uploaded")
    )
    checkbox.set_value(True)
    app.run(timeout=60)
    next(item for item in app.button if item.label == "Reset demo workspace").click()
    app.run(timeout=60)

    assert not app.exception
    assert store.summary()["total_runs"] == 0
    assert any("Workspace reset" in item.value for item in app.success)


def test_streamlit_pending_review_controls_render(tmp_path, monkeypatch):
    data_directory = tmp_path / "app-data"
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(data_directory))
    store = ObservabilityService(data_directory / "observability.sqlite3")
    store.record_workflow_run(make_result(decision=FinalDecision.HUMAN_REVIEW))
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(app_path).run(timeout=60)

    assert not app.exception
    assert any(element.label.startswith("Pending ·") for element in app.expander)
    assert any(element.label == "Corrected answer" for element in app.text_area)
    assert any(element.label == "Reviewer comments" for element in app.text_area)
    assert any(button.label == "Approve answer" for button in app.button)
    assert any(button.label == "Reject answer" for button in app.button)
    assert any(button.label == "Submit corrected answer" for button in app.button)
    next(button for button in app.button if button.label == "Approve answer").click()
    app.run(timeout=60)
    assert not app.exception
    assert store.pending_reviews() == []
    assert store.review_history()[0]["decision"] == "APPROVE"
    assert any("APPROVE ·" in item.label for item in app.expander)
