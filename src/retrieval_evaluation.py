"""Retrieval relevance metrics for a single expected-answer case."""

from src.evaluation_dataset import EvaluationCase


def evaluate_retrieval(case: EvaluationCase, response) -> dict:
    """Measure expected-source recall at the case's relevance threshold."""
    retrieved = response.retrieved_chunks
    retrieved_ids = {chunk["document_id"] for chunk in retrieved}
    best_scores = {
        source_id: max(
            (
                float(chunk.get("similarity", 0.0))
                for chunk in retrieved
                if chunk["document_id"] == source_id
            ),
            default=0.0,
        )
        for source_id in case.expected_sources
    }

    if case.should_refuse and not case.expected_sources:
        refused = bool(response.refusal_reason)
        return {
            "score": 1.0 if refused else 0.0,
            "passed": refused,
            "relevant_source_ids": [],
            "missing_source_ids": [],
            "best_relevance_score": max(
                (float(chunk.get("similarity", 0.0)) for chunk in retrieved),
                default=0.0,
            ),
            "explanation": (
                "The case expects a refusal and the pipeline refused."
                if refused
                else "The case expects a refusal, but the pipeline answered."
            ),
        }

    relevant = [
        source_id
        for source_id, score in best_scores.items()
        if score >= case.minimum_relevance_score
    ]
    missing = sorted(set(case.expected_sources) - set(relevant))
    score = len(relevant) / len(case.expected_sources) if case.expected_sources else 0.0
    best = max(best_scores.values(), default=0.0)
    return {
        "score": round(score, 3),
        "passed": score == 1.0,
        "relevant_source_ids": sorted(relevant),
        "missing_source_ids": missing,
        "best_relevance_score": round(best, 3),
        "minimum_relevance_score": case.minimum_relevance_score,
        "explanation": (
            "All expected sources were retrieved above the case threshold."
            if score == 1.0
            else f"Expected sources missing or below threshold: {', '.join(missing) or 'none'}."
        ),
        "retrieved_source_ids": sorted(retrieved_ids),
    }
