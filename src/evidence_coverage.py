"""Expected-point coverage checks against answer text and cited evidence."""

from src.unsupported_claims import detect_unsupported_claims


def evaluate_evidence_coverage(case, response) -> dict:
    """Measure the fraction of expected answer points visibly grounded in citations."""
    detection = detect_unsupported_claims(
        response, minimum_confidence=case.minimum_relevance_score
    )
    supported_claims = [
        claim for claim in detection.get("claims", []) if claim["supported"]
    ]
    covered = []
    missing = []
    for point in case.expected_answer_points:
        matched = any(
            point.casefold() in claim["text"].casefold()
            and any(
                point.casefold() in evidence["excerpt"].casefold()
                for evidence in claim["supporting_evidence"]
            )
            for claim in supported_claims
        )
        (covered if matched else missing).append(point)
    if not case.expected_answer_points:
        score = 1.0 if case.should_refuse and response.refusal_reason else 0.0
    else:
        score = len(covered) / len(case.expected_answer_points)
    return {
        "score": round(score, 3),
        "passed": score == 1.0,
        "covered_points": covered,
        "missing_points": missing,
        "explanation": (
            "All expected points appear in the answer and cited evidence."
            if score == 1.0
            else f"{len(missing)} of {len(case.expected_answer_points)} expected points were not grounded."
        ),
    }
