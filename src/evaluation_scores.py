"""Deterministic educational metric aggregation and overall score calculation."""

from statistics import mean

WEIGHTS = {
    "retrieval_score": 0.20,
    "citation_score": 0.15,
    "evidence_coverage_score": 0.20,
    "refusal_accuracy": 0.15,
    "unsupported_claim_score": 0.20,
    "confidence_behavior_score": 0.10,
}


def calculate_evaluation_scores(case_results: list[dict]) -> dict:
    """Aggregate recorded case measurements using documented fixed weights."""
    if not case_results:
        raise ValueError("At least one case result is required.")
    metrics = {
        "retrieval_score": mean(case["retrieval"]["score"] for case in case_results),
        "citation_score": mean(
            case["citations_evaluation"]["score"] for case in case_results
        ),
        "evidence_coverage_score": mean(
            case["evidence_coverage"]["score"] for case in case_results
        ),
        "refusal_accuracy": mean(
            float(case["refusal_correct"]) for case in case_results
        ),
        "unsupported_claim_score": mean(
            float(not case["hallucination"]["hallucination_detected"])
            for case in case_results
        ),
        "confidence_behavior_score": mean(
            float(case["confidence_behavior"]["passed"]) for case in case_results
        ),
        "average_latency_ms": mean(case["latency_ms"] for case in case_results),
        "average_retrieved_chunks": mean(
            case["retrieved_chunk_count"] for case in case_results
        ),
        "total_retrieved_chunks": sum(
            case["retrieved_chunk_count"] for case in case_results
        ),
    }
    overall = sum(metrics[key] * weight for key, weight in WEIGHTS.items())
    metrics["overall_score"] = overall
    return {
        key: round(value, 3) if isinstance(value, float) else value
        for key, value in metrics.items()
    }
