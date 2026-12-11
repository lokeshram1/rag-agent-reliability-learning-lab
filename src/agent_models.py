"""Structured records emitted by the deterministic agent workflow."""

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class FinalDecision(StrEnum):
    """Terminal route chosen by the workflow's explicit policy rules."""

    ANSWER = "ANSWER"
    REFUSE = "REFUSE"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    ERROR = "ERROR"


@dataclass
class AgentState:
    """Mutable working context passed between deterministic workflow states."""

    question: str
    question_type: str = "unclassified"
    retrieved_chunks: list[dict] = field(default_factory=list)
    rag_response: Any | None = None
    retrieval_quality: float | None = None
    citation_verification: dict = field(default_factory=dict)
    security_check: dict = field(default_factory=dict)
    confidence: float | None = None
    decision: FinalDecision | None = None
    decision_reason: str | None = None
    error: "ErrorDetails | None" = None


@dataclass(frozen=True)
class WorkflowStep:
    """Input, output, status, and runtime for one workflow state."""

    name: str
    input: Any
    output: Any
    status: str
    execution_time_ms: int


@dataclass(frozen=True)
class WorkflowTrace:
    """Ordered execution trace for one agent run."""

    steps: tuple[WorkflowStep, ...]
    total_execution_time_ms: int
    step_limit: int


@dataclass(frozen=True)
class ErrorDetails:
    """Safe, user-displayable error information without internal prompts."""

    category: str
    step: str
    message: str
    retryable: bool = False


@dataclass
class AgentRunResult:
    """Final workflow outcome and evidence suitable for the UI or JSON use."""

    question: str
    decision: FinalDecision
    answer: str
    confidence: float | None
    citations: list[dict]
    retrieved_sources: list[dict]
    citation_verification: dict
    security_check: dict
    human_review_reason: str | None
    refusal_reason: str | None
    error: ErrorDetails | None
    trace: WorkflowTrace
    run_id: str | None = None

    def to_dict(self) -> dict:
        """Return a JSON-ready representation with enum values normalized."""
        data = asdict(self)
        data["decision"] = self.decision.value
        return data
