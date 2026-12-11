"""Validated loading for deterministic RAG evaluation cases."""

import json
import math
from dataclasses import dataclass
from pathlib import Path


class EvaluationDatasetError(ValueError):
    """Raised when the evaluation dataset is missing or malformed."""


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    question: str
    expected_answer_points: tuple[str, ...]
    expected_sources: tuple[str, ...]
    should_refuse: bool
    minimum_relevance_score: float


@dataclass(frozen=True)
class EvaluationDataset:
    dataset_name: str
    cases: tuple[EvaluationCase, ...]


def load_evaluation_dataset(path: Path) -> EvaluationDataset:
    """Load and validate a JSON evaluation dataset."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EvaluationDatasetError(
            f"Could not load evaluation dataset: {exc}"
        ) from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise EvaluationDatasetError(
            "Dataset must be an object containing a cases list."
        )

    dataset_name = payload.get("dataset_name")
    if not isinstance(dataset_name, str) or not dataset_name.strip():
        raise EvaluationDatasetError("dataset_name must be a non-empty string.")

    cases = []
    seen_ids = set()
    required = {
        "case_id",
        "question",
        "expected_answer_points",
        "expected_sources",
        "should_refuse",
        "minimum_relevance_score",
    }
    for index, raw in enumerate(payload["cases"]):
        if not isinstance(raw, dict) or not required.issubset(raw):
            raise EvaluationDatasetError(f"Case {index} is missing required fields.")
        case_id = raw["case_id"]
        question = raw["question"]
        points = raw["expected_answer_points"]
        sources = raw["expected_sources"]
        threshold = raw["minimum_relevance_score"]
        if not isinstance(case_id, str) or not case_id.strip() or case_id in seen_ids:
            raise EvaluationDatasetError(
                f"Case {index} has an invalid or duplicate case_id."
            )
        if not isinstance(question, str) or not question.strip():
            raise EvaluationDatasetError(f"Case {case_id} has an empty question.")
        if not isinstance(points, list) or not all(
            isinstance(item, str) and item for item in points
        ):
            raise EvaluationDatasetError(
                f"Case {case_id} has invalid expected_answer_points."
            )
        if not isinstance(sources, list) or not all(
            isinstance(item, str) and item for item in sources
        ):
            raise EvaluationDatasetError(
                f"Case {case_id} has invalid expected_sources."
            )
        if not isinstance(raw["should_refuse"], bool):
            raise EvaluationDatasetError(
                f"Case {case_id} should_refuse must be a boolean."
            )
        if (
            not isinstance(threshold, (int, float))
            or not math.isfinite(threshold)
            or not 0 <= threshold <= 1
        ):
            raise EvaluationDatasetError(
                f"Case {case_id} has an invalid relevance threshold."
            )
        if raw["should_refuse"] and points:
            raise EvaluationDatasetError(
                f"Refusal case {case_id} must not expect answer points."
            )
        seen_ids.add(case_id)
        cases.append(
            EvaluationCase(
                case_id=case_id,
                question=question.strip(),
                expected_answer_points=tuple(points),
                expected_sources=tuple(sources),
                should_refuse=raw["should_refuse"],
                minimum_relevance_score=float(threshold),
            )
        )
    if not cases:
        raise EvaluationDatasetError(
            "Evaluation dataset must include at least one case."
        )
    return EvaluationDataset(dataset_name=dataset_name, cases=tuple(cases))
