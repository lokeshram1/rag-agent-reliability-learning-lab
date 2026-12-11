"""Citation integrity metrics for RAG answers."""

from src.unsupported_claims import detect_unsupported_claims


def evaluate_citations(response) -> dict:
    """Check each factual answer line for a valid, supporting citation."""
    detection = detect_unsupported_claims(response)
    claims = detection.get("claims", [])
    if not claims:
        correct = bool(response.refusal_reason) and not response.citations
        return {
            "score": 1.0 if correct else 0.0,
            "passed": correct,
            "correct_claims": 0,
            "total_claims": 0,
            "issues": []
            if correct
            else ["No cited answer claims were available to verify."],
            "explanation": (
                "Refusal contains no factual claims or citations."
                if correct
                else "Expected factual claims and citations, but none were available."
            ),
        }
    correct_count = sum(1 for claim in claims if claim["supported"])
    issues = [
        f"Unsupported citation for statement: {claim['text']}"
        for claim in claims
        if not claim["supported"]
    ]
    score = correct_count / len(claims)
    return {
        "score": round(score, 3),
        "passed": score == 1.0,
        "correct_claims": correct_count,
        "total_claims": len(claims),
        "issues": issues,
        "explanation": (
            "Every factual statement has a citation that matches retrieved evidence."
            if score == 1.0
            else "One or more statements lack a valid supporting citation."
        ),
    }
