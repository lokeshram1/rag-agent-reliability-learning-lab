"""JSON report assembly and deterministic serialization."""

import json

from src.evaluation_scores import calculate_evaluation_scores


def build_evaluation_report(dataset_name: str, case_results: list[dict]) -> dict:
    """Create a timestamp-free report from measured case outputs."""
    passed = sum(bool(case["passed"]) for case in case_results)
    metrics = calculate_evaluation_scores(case_results)
    return {
        "report_version": "1.0",
        "label": "Educational deterministic evaluation",
        "dataset_name": dataset_name,
        "total_test_cases": len(case_results),
        "passed_tests": passed,
        "failed_tests": len(case_results) - passed,
        "overall_score": metrics["overall_score"],
        "metrics": metrics,
        "cases": case_results,
    }


def evaluation_report_json(report: dict) -> str:
    """Serialize an evaluation report consistently for download or comparison."""
    return json.dumps(
        report, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
    )
