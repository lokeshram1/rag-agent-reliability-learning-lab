"""Reproducible execution of deterministic RAG evaluation cases."""

from dataclasses import asdict
from pathlib import Path

from src.citation_evaluation import evaluate_citations
from src.evaluation_dataset import load_evaluation_dataset
from src.evaluation_report import build_evaluation_report
from src.evidence_coverage import evaluate_evidence_coverage
from src.retrieval_evaluation import evaluate_retrieval
from src.unsupported_claims import detect_unsupported_claims


class EvaluationRunner:
    """Run a fixed dataset through the configured deterministic RAG pipeline."""

    def __init__(self, rag_pipeline, dataset_path: Path, *, top_k: int = 5) -> None:
        if top_k < 1:
            raise ValueError("top_k must be at least one.")
        self.rag_pipeline = rag_pipeline
        self.dataset_path = Path(dataset_path)
        self.top_k = top_k

    def run(self) -> dict:
        """Evaluate every case and return its measured, explainable report."""
        dataset = load_evaluation_dataset(self.dataset_path)
        case_results = []
        for case in dataset.cases:
            response = self.rag_pipeline.answer(case.question, top_k=self.top_k)
            retrieval = evaluate_retrieval(case, response)
            citations = evaluate_citations(response)
            coverage = evaluate_evidence_coverage(case, response)
            hallucination = detect_unsupported_claims(
                response, minimum_confidence=case.minimum_relevance_score
            )
            refusal_correct = bool(response.refusal_reason) == case.should_refuse
            if case.should_refuse:
                confidence_passed = refusal_correct and (
                    response.confidence is None
                    or response.confidence < case.minimum_relevance_score
                )
            else:
                confidence_passed = (
                    not response.refusal_reason
                    and response.confidence is not None
                    and response.confidence >= case.minimum_relevance_score
                )

            failures = []
            if not retrieval["passed"]:
                failures.append(retrieval["explanation"])
            if not citations["passed"]:
                failures.extend(citations["issues"] or [citations["explanation"]])
            if not coverage["passed"]:
                failures.append(coverage["explanation"])
            if not refusal_correct:
                failures.append(
                    "Expected refusal behavior did not match the observed response."
                )
            if hallucination["hallucination_detected"]:
                failures.extend(
                    item["text"] for item in hallucination["unsupported_claims"]
                )
            if not confidence_passed:
                failures.append(
                    "Confidence did not match the evidence/refusal expectation."
                )
            if response.latency_ms < 0:
                failures.append("Measured latency was negative.")

            case_results.append(
                {
                    "case_id": case.case_id,
                    "question": case.question,
                    "expected_answer_points": list(case.expected_answer_points),
                    "expected_sources": list(case.expected_sources),
                    "should_refuse": case.should_refuse,
                    "minimum_relevance_score": case.minimum_relevance_score,
                    "answer": response.answer,
                    "response_mode": response.response_mode,
                    "refusal_reason": response.refusal_reason,
                    "confidence": response.confidence,
                    "latency_ms": response.latency_ms,
                    "retrieved_chunk_count": len(response.retrieved_chunks),
                    "retrieved_chunks": response.retrieved_chunks,
                    "citations": [asdict(item) for item in response.citations],
                    "retrieval": retrieval,
                    "citations_evaluation": citations,
                    "evidence_coverage": coverage,
                    "hallucination": hallucination,
                    "refusal_correct": refusal_correct,
                    "confidence_behavior": {
                        "passed": confidence_passed,
                        "explanation": (
                            "Confidence is consistent with the expected answer/refusal behavior."
                            if confidence_passed
                            else "Confidence is missing or inconsistent with the evidence threshold."
                        ),
                    },
                    "failure_reasons": failures,
                    "passed": not failures,
                }
            )
        return build_evaluation_report(dataset.dataset_name, case_results)
