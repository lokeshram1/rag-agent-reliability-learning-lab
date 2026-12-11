"""Deterministic claim-to-evidence checks and human-review routing."""

import re

_CITATION_PATTERN = re.compile(r"\[(C\d+)\]")
_CITATION_CLEANER = re.compile(r"\s*\[C\d+\]")


def extract_answer_claims(response) -> list[dict]:
    """Extract factual answer lines and their inline citation identifiers."""
    if response.refusal_reason:
        return []
    answer = response.answer.strip()
    mode_prefix = f"{response.response_mode}."
    if answer.startswith(mode_prefix):
        answer = answer[len(mode_prefix) :].strip()
    claims = []
    for line in answer.splitlines():
        text = _CITATION_CLEANER.sub("", line).strip()
        if text:
            claims.append(
                {
                    "text": text,
                    "citation_ids": _CITATION_PATTERN.findall(line),
                }
            )
    return claims


def detect_unsupported_claims(response, minimum_confidence: float = 0.15) -> dict:
    """Flag answer statements not verbatim in their cited retrieved evidence."""
    if response.refusal_reason:
        return {
            "hallucination_detected": False,
            "unsupported_claims": [],
            "review_status": "refused",
            "requires_human_review": False,
            "explanation": "A refusal is not treated as a hallucination.",
        }

    chunks = {chunk["record_id"]: chunk for chunk in response.retrieved_chunks}
    citations = {citation.citation_id: citation for citation in response.citations}
    claims = []
    unsupported = []
    for claim in extract_answer_claims(response):
        evidence = []
        missing = []
        if not claim["citation_ids"]:
            missing.append("The statement has no citation.")
        for citation_id in claim["citation_ids"]:
            citation = citations.get(citation_id)
            if citation is None:
                missing.append(
                    f"Citation [{citation_id}] is not present in the response sources."
                )
                continue
            chunk = chunks.get(citation.record_id)
            if chunk is None or chunk["document_id"] != citation.document_id:
                missing.append(
                    f"Citation [{citation_id}] does not match a retrieved chunk."
                )
                continue
            if claim["text"].casefold() not in citation.excerpt.casefold():
                missing.append(
                    f"Citation [{citation_id}] does not contain this statement."
                )
                continue
            if claim["text"].casefold() not in chunk["matching_text"].casefold():
                missing.append(
                    f"Retrieved chunk for [{citation_id}] does not support this statement."
                )
                continue
            evidence.append(
                {
                    "citation_id": citation_id,
                    "document_name": citation.document_name,
                    "excerpt": citation.excerpt,
                }
            )
        result = {
            "text": claim["text"],
            "citation_ids": claim["citation_ids"],
            "supported": bool(evidence),
            "supporting_evidence": evidence,
            "missing_evidence": missing,
        }
        claims.append(result)
        if not result["supported"]:
            unsupported.append(result)

    low_confidence = (
        response.confidence is None or response.confidence < minimum_confidence
    )
    requires_review = bool(unsupported) or low_confidence
    status = "human_review" if requires_review else "supported"
    explanation = (
        "Unsupported or low-evidence answer requires human review."
        if requires_review
        else "Every answer statement is supported by its cited retrieved evidence."
    )
    return {
        "hallucination_detected": bool(unsupported),
        "unsupported_claims": unsupported,
        "claims": claims,
        "review_status": status,
        "requires_human_review": requires_review,
        "low_confidence": low_confidence,
        "explanation": explanation,
    }
