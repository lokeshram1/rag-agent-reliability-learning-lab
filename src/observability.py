"""Privacy-conscious SQLite persistence for workflow telemetry and review."""

import hashlib
import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path

from src.agent_models import AgentRunResult
from src.database import _connect

_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_ -]?key|password|secret|token)\s*[:=]\s*[^\s,;]+"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{10,}\b"),
)
REVIEWER_LABEL = "Demo-mode reviewer (identity unverified)"
MAX_REVIEW_TEXT_LENGTH = 8000


def redact_sensitive_text(text: str) -> str:
    """Redact common credential forms before storing review-only text."""
    cleaned = text[:MAX_REVIEW_TEXT_LENGTH]
    for pattern in _SECRET_PATTERNS:
        cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned


class ObservabilityService:
    """Store hashes, workflow metrics, and human-review records in SQLite."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with _connect(self.database_path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS workflow_runs (
                    run_id TEXT PRIMARY KEY,
                    question_hash TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    final_decision TEXT NOT NULL,
                    confidence REAL,
                    retrieved_chunk_count INTEGER NOT NULL,
                    citation_verified INTEGER,
                    security_passed INTEGER,
                    total_latency_ms INTEGER NOT NULL,
                    error_category TEXT,
                    human_review_status TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workflow_steps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL REFERENCES workflow_runs(run_id) ON DELETE CASCADE,
                    step_index INTEGER NOT NULL,
                    step_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    latency_ms INTEGER NOT NULL,
                    error_category TEXT,
                    UNIQUE(run_id, step_index)
                );
                CREATE TABLE IF NOT EXISTS human_review_requests (
                    request_id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL UNIQUE REFERENCES workflow_runs(run_id) ON DELETE CASCADE,
                    question TEXT NOT NULL,
                    proposed_answer TEXT NOT NULL,
                    confidence REAL,
                    retrieved_sources_json TEXT NOT NULL,
                    review_reason TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS review_decisions (
                    decision_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL REFERENCES human_review_requests(request_id) ON DELETE CASCADE,
                    decision TEXT NOT NULL CHECK(decision IN ('APPROVE', 'REJECT', 'CORRECT')),
                    corrected_answer TEXT,
                    reviewer_label TEXT NOT NULL,
                    reviewed_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS review_comments (
                    comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    decision_id TEXT NOT NULL REFERENCES review_decisions(decision_id) ON DELETE CASCADE,
                    comment TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat(timespec="milliseconds")

    def record_workflow_run(self, result: AgentRunResult) -> str:
        """Persist privacy-limited run and step metrics; create review if needed."""
        run_id = str(uuid.uuid4())
        timestamp = self._now()
        question_hash = hashlib.sha256(result.question.encode("utf-8")).hexdigest()
        review_status = (
            "pending" if result.decision.value == "HUMAN_REVIEW" else "not_required"
        )
        citation_verified = result.citation_verification.get("passed")
        security_passed = result.security_check.get("passed")
        with _connect(self.database_path) as connection:
            connection.execute(
                "INSERT INTO workflow_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    run_id,
                    question_hash,
                    timestamp,
                    result.decision.value,
                    result.confidence,
                    len(result.retrieved_sources),
                    None if citation_verified is None else int(bool(citation_verified)),
                    None if security_passed is None else int(bool(security_passed)),
                    result.trace.total_execution_time_ms,
                    result.error.category if result.error else None,
                    review_status,
                ),
            )
            connection.executemany(
                "INSERT INTO workflow_steps "
                "(run_id, step_index, step_name, status, latency_ms, error_category) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (
                        run_id,
                        index,
                        step.name,
                        step.status,
                        step.execution_time_ms,
                        result.error.category
                        if result.error and step.name == result.error.step
                        else None,
                    )
                    for index, step in enumerate(result.trace.steps)
                ],
            )
            if result.decision.value == "HUMAN_REVIEW":
                request_id = str(uuid.uuid4())
                source_metadata = [
                    {
                        key: source.get(key)
                        for key in (
                            "document_id",
                            "document_name",
                            "source_type",
                            "page_number",
                            "chunk_index",
                            "similarity",
                            "record_id",
                        )
                    }
                    for source in result.retrieved_sources
                ]
                connection.execute(
                    "INSERT INTO human_review_requests VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
                    (
                        request_id,
                        run_id,
                        redact_sensitive_text(result.question),
                        redact_sensitive_text(result.answer),
                        result.confidence,
                        json.dumps(source_metadata, sort_keys=True),
                        redact_sensitive_text(
                            result.human_review_reason or "Evidence needs review."
                        ),
                        timestamp,
                    ),
                )
        result.run_id = run_id
        return run_id

    def summary(self) -> dict:
        """Return run counts and aggregate metrics without question content."""
        with _connect(self.database_path) as connection:
            total = connection.execute("SELECT COUNT(*) FROM workflow_runs").fetchone()[
                0
            ]
            counts = {
                decision: connection.execute(
                    "SELECT COUNT(*) FROM workflow_runs WHERE final_decision = ?",
                    (decision,),
                ).fetchone()[0]
                for decision in ("ANSWER", "REFUSE", "HUMAN_REVIEW", "ERROR")
            }
            latency, confidence = connection.execute(
                "SELECT AVG(total_latency_ms), AVG(confidence) FROM workflow_runs"
            ).fetchone()
            errors = [
                dict(row)
                for row in connection.execute(
                    "SELECT error_category, COUNT(*) AS count FROM workflow_runs "
                    "WHERE error_category IS NOT NULL GROUP BY error_category ORDER BY error_category"
                ).fetchall()
            ]
        return {
            "total_runs": total,
            "decision_counts": counts,
            "average_latency_ms": round(latency or 0, 2),
            "average_confidence": round(confidence, 3)
            if confidence is not None
            else None,
            "error_summary": errors,
        }

    def clear_history(self) -> None:
        """Clear workflow and review history while retaining the database schema."""
        with _connect(self.database_path) as connection:
            connection.execute("DELETE FROM workflow_runs")

    def recent_runs(self, limit: int = 20) -> list[dict]:
        """Return recent privacy-safe run summaries."""
        with _connect(self.database_path) as connection:
            rows = connection.execute(
                "SELECT run_id, question_hash, timestamp, final_decision, confidence, "
                "retrieved_chunk_count, citation_verified, security_passed, "
                "total_latency_ms, error_category, human_review_status "
                "FROM workflow_runs ORDER BY timestamp DESC LIMIT ?",
                (max(1, min(limit, 100)),),
            ).fetchall()
        return [dict(row) for row in rows]

    def run_details(self, run_id: str) -> dict | None:
        """Return one run summary with redacted timing/error-only step records."""
        with _connect(self.database_path) as connection:
            run = connection.execute(
                "SELECT * FROM workflow_runs WHERE run_id = ?", (run_id,)
            ).fetchone()
            if not run:
                return None
            steps = connection.execute(
                "SELECT step_index, step_name, status, latency_ms, error_category "
                "FROM workflow_steps WHERE run_id = ? ORDER BY step_index",
                (run_id,),
            ).fetchall()
        return {**dict(run), "steps": [dict(step) for step in steps]}

    def pending_reviews(self) -> list[dict]:
        """List pending requests, with only source metadata and necessary review text."""
        with _connect(self.database_path) as connection:
            rows = connection.execute(
                "SELECT * FROM human_review_requests WHERE status = 'pending' "
                "ORDER BY created_at, request_id"
            ).fetchall()
        items = [dict(row) for row in rows]
        for item in items:
            item["retrieved_sources"] = json.loads(item.pop("retrieved_sources_json"))
        return items

    def submit_review(
        self,
        request_id: str,
        decision: str,
        *,
        corrected_answer: str = "",
        comments: str = "",
    ) -> str:
        """Store an unverified demo-mode review decision and optional comment."""
        normalized = decision.upper()
        if normalized not in {"APPROVE", "REJECT", "CORRECT"}:
            raise ValueError("Decision must be APPROVE, REJECT, or CORRECT.")
        corrected = (
            redact_sensitive_text(corrected_answer.strip())
            if corrected_answer.strip()
            else None
        )
        if normalized == "CORRECT" and not corrected:
            raise ValueError("A corrected answer is required for CORRECT.")
        decision_id = str(uuid.uuid4())
        now = self._now()
        with _connect(self.database_path) as connection:
            request = connection.execute(
                "SELECT run_id FROM human_review_requests WHERE request_id = ? AND status = 'pending'",
                (request_id,),
            ).fetchone()
            if not request:
                raise ValueError("Review request was not found or is already complete.")
            connection.execute(
                "INSERT INTO review_decisions VALUES (?, ?, ?, ?, ?, ?)",
                (decision_id, request_id, normalized, corrected, REVIEWER_LABEL, now),
            )
            if comments.strip():
                connection.execute(
                    "INSERT INTO review_comments (decision_id, comment, created_at) VALUES (?, ?, ?)",
                    (decision_id, redact_sensitive_text(comments.strip()), now),
                )
            connection.execute(
                "UPDATE human_review_requests SET status = 'completed' WHERE request_id = ?",
                (request_id,),
            )
            connection.execute(
                "UPDATE workflow_runs SET human_review_status = ? WHERE run_id = ?",
                (normalized.lower(), request["run_id"]),
            )
        return decision_id

    def review_history(self, limit: int = 100) -> list[dict]:
        """Return completed decisions and their comments in chronological order."""
        with _connect(self.database_path) as connection:
            rows = connection.execute(
                "SELECT d.decision_id, d.request_id, d.decision, d.corrected_answer, "
                "d.reviewer_label, d.reviewed_at, r.run_id, r.question "
                "FROM review_decisions AS d JOIN human_review_requests AS r "
                "ON r.request_id = d.request_id ORDER BY d.reviewed_at DESC LIMIT ?",
                (max(1, min(limit, 500)),),
            ).fetchall()
            history = []
            for row in rows:
                item = dict(row)
                item["comments"] = [
                    comment["comment"]
                    for comment in connection.execute(
                        "SELECT comment FROM review_comments WHERE decision_id = ? ORDER BY comment_id",
                        (item["decision_id"],),
                    ).fetchall()
                ]
                history.append(item)
        return history
