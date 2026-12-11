"""Bounded deterministic state machine for reliable grounded question answering."""

from collections.abc import Callable
from dataclasses import asdict
from time import perf_counter

from src.agent_models import (
    AgentRunResult,
    AgentState,
    ErrorDetails,
    FinalDecision,
    WorkflowStep,
    WorkflowTrace,
)
from src.citation_evaluation import evaluate_citations
from src.citations import build_citations
from src.confidence import calculate_confidence
from src.insufficient_evidence import MINIMUM_EVIDENCE_SIMILARITY, refusal_reason
from src.rag_models import RAGResponse
from src.security import MAX_QUESTION_LENGTH, detect_instruction_attack
from src.unsupported_claims import detect_unsupported_claims

STATE_NAMES = (
    "receive_question",
    "validate_question",
    "check_prompt_injection",
    "classify_question",
    "retrieve_documents",
    "evaluate_retrieval",
    "generate_grounded_response",
    "verify_citations_and_evidence",
    "calculate_confidence",
    "decide_route",
    "return_response",
)
MAX_WORKFLOW_STEPS = len(STATE_NAMES)
MINIMUM_ANSWER_SIMILARITY = 0.25


class _WorkflowFailure(Exception):
    def __init__(self, decision: FinalDecision, reason: str) -> None:
        self.decision = decision
        self.reason = reason


class AgentWorkflow:
    """Run a fixed, loop-free sequence of independently callable states."""

    def __init__(
        self,
        rag_pipeline,
        *,
        top_k: int = 5,
        document_id: str | None = None,
        timeout_seconds: float = 10.0,
        observer=None,
    ) -> None:
        if not 1 <= top_k <= 50:
            raise ValueError("top_k must be between 1 and 50")
        if timeout_seconds < 0:
            raise ValueError("timeout_seconds cannot be negative")
        self.rag_pipeline = rag_pipeline
        self.top_k = top_k
        self.document_id = document_id
        self.timeout_seconds = timeout_seconds
        self.observer = observer

    @staticmethod
    def validate_question(question: str) -> tuple[bool, str]:
        """Validate one question independently of workflow execution."""
        if not isinstance(question, str) or not question.strip():
            return False, "Enter a question before running the workflow."
        if len(question.strip()) > MAX_QUESTION_LENGTH:
            return (
                False,
                f"Question exceeds the {MAX_QUESTION_LENGTH}-character safety limit.",
            )
        return True, "Question is non-empty and within the configured length limit."

    @staticmethod
    def check_security(question: str) -> dict:
        """Reuse the Stage 6 instruction-override detector."""
        detected = detect_instruction_attack(question)
        return {
            "passed": not detected,
            "attack_detected": detected,
            "explanation": "Potential instruction override detected."
            if detected
            else "No known instruction-override pattern detected.",
        }

    @staticmethod
    def classify_question(question: str) -> str:
        """Small deterministic routing label; it does not make factual claims."""
        lowered = question.casefold()
        if any(term in lowered for term in ("compare", "difference", "versus")):
            return "comparison"
        if any(term in lowered for term in ("how do", "how should", "steps")):
            return "how-to"
        if any(term in lowered for term in ("what is", "define", "explain")):
            return "definition"
        return "general"

    def run(self, question: str) -> AgentRunResult:
        """Execute the bounded workflow and return its complete trace."""
        started = perf_counter()
        normalized = question.strip() if isinstance(question, str) else ""
        state = AgentState(question=normalized)
        steps: list[WorkflowStep] = []

        def execute(name: str, input_value, operation: Callable[[], object]):
            if len(steps) >= MAX_WORKFLOW_STEPS:
                raise _WorkflowFailure(
                    FinalDecision.ERROR, "Workflow step limit reached."
                )
            elapsed = perf_counter() - started
            if elapsed >= self.timeout_seconds:
                state.error = ErrorDetails(
                    "timeout", name, "Workflow time budget expired before this step."
                )
                state.decision = FinalDecision.ERROR
                state.decision_reason = state.error.message
                steps.append(
                    WorkflowStep(name, input_value, state.error.message, "error", 0)
                )
                raise _WorkflowFailure(FinalDecision.ERROR, state.error.message)
            step_started = perf_counter()
            try:
                output = operation()
                duration = max(0, round((perf_counter() - step_started) * 1000))
                if perf_counter() - started > self.timeout_seconds:
                    raise TimeoutError("Workflow time budget expired during this step.")
                steps.append(
                    WorkflowStep(name, input_value, output, "success", duration)
                )
                return output
            except _WorkflowFailure:
                raise
            except TimeoutError as exc:
                state.error = ErrorDetails("timeout", name, str(exc))
                state.decision = FinalDecision.ERROR
                state.decision_reason = state.error.message
                steps.append(
                    WorkflowStep(
                        name,
                        input_value,
                        state.error.message,
                        "error",
                        max(0, round((perf_counter() - step_started) * 1000)),
                    )
                )
                raise _WorkflowFailure(
                    FinalDecision.ERROR, state.error.message
                ) from exc
            except Exception as exc:
                category = "retrieval" if name == "retrieve_documents" else "workflow"
                if name == "generate_grounded_response":
                    category = "answer_generation"
                state.error = ErrorDetails(
                    category,
                    name,
                    f"{name.replace('_', ' ').capitalize()} failed safely ({type(exc).__name__}).",
                )
                state.decision = FinalDecision.ERROR
                state.decision_reason = state.error.message
                steps.append(
                    WorkflowStep(
                        name,
                        input_value,
                        state.error.message,
                        "error",
                        max(0, round((perf_counter() - step_started) * 1000)),
                    )
                )
                raise _WorkflowFailure(
                    FinalDecision.ERROR, state.error.message
                ) from exc

        try:
            execute(
                "receive_question",
                {"provided": isinstance(question, str)},
                lambda: normalized,
            )

            valid, validation_message = execute(
                "validate_question",
                {"character_count": len(normalized)},
                lambda: self.validate_question(normalized),
            )
            if not valid:
                state.decision = FinalDecision.REFUSE
                state.decision_reason = validation_message
                raise _WorkflowFailure(state.decision, validation_message)

            state.security_check = execute(
                "check_prompt_injection",
                {"question": normalized},
                lambda: self.check_security(normalized),
            )
            if state.security_check["attack_detected"]:
                state.decision = FinalDecision.REFUSE
                state.decision_reason = (
                    "Potential prompt injection was refused before retrieval."
                )
                raise _WorkflowFailure(state.decision, state.decision_reason)

            state.question_type = execute(
                "classify_question",
                {"question": normalized},
                lambda: self.classify_question(normalized),
            )
            state.retrieved_chunks = execute(
                "retrieve_documents",
                {"top_k": self.top_k, "document_id": self.document_id},
                lambda: self.rag_pipeline.retrieval_service.search(
                    normalized, top_k=self.top_k, document_id=self.document_id
                ),
            )

            scores = [
                float(chunk.get("similarity", 0.0)) for chunk in state.retrieved_chunks
            ]
            state.retrieval_quality = max(scores, default=0.0)
            execute(
                "evaluate_retrieval",
                {"retrieved_count": len(state.retrieved_chunks)},
                lambda: {
                    "best_similarity": state.retrieval_quality,
                    "minimum_answer_similarity": MINIMUM_EVIDENCE_SIMILARITY,
                    "review_threshold": MINIMUM_ANSWER_SIMILARITY,
                },
            )
            if (
                not state.retrieved_chunks
                or state.retrieval_quality < MINIMUM_EVIDENCE_SIMILARITY
            ):
                state.decision = FinalDecision.REFUSE
                state.decision_reason = "Retrieved evidence was empty or below the minimum relevance threshold."
                raise _WorkflowFailure(state.decision, state.decision_reason)
            if state.retrieval_quality < MINIMUM_ANSWER_SIMILARITY:
                state.decision = FinalDecision.HUMAN_REVIEW
                state.decision_reason = "Retrieved evidence is weak and needs human review before answering."
                raise _WorkflowFailure(state.decision, state.decision_reason)

            citation_generation_issue = False

            def generate():
                nonlocal citation_generation_issue
                statements = self.rag_pipeline.answer_provider.generate(
                    normalized, state.retrieved_chunks
                )
                grounded, citations = build_citations(
                    statements, state.retrieved_chunks
                )
                citation_generation_issue = bool(statements) and len(grounded) != len(
                    statements
                )
                reason = refusal_reason(
                    normalized, state.retrieved_chunks, grounded, citations
                )
                if reason:
                    answer = "I can’t answer from the indexed evidence."
                    citations = []
                else:
                    body = "\n".join(
                        f"{statement.text} "
                        + " ".join(f"[{item}]" for item in statement.citation_ids)
                        for statement in grounded
                    )
                    answer = (
                        f"{self.rag_pipeline.answer_provider.response_mode}.\n\n{body}"
                    )
                confidence = calculate_confidence(citations)
                return RAGResponse(
                    question=normalized,
                    answer=answer,
                    response_mode=self.rag_pipeline.answer_provider.response_mode,
                    confidence=confidence,
                    citations=citations,
                    retrieved_chunks=state.retrieved_chunks,
                    refusal_reason=reason,
                )

            state.rag_response = execute(
                "generate_grounded_response",
                {"evidence_chunks": len(state.retrieved_chunks)},
                generate,
            )
            state.citation_verification = execute(
                "verify_citations_and_evidence",
                {"citation_count": len(state.rag_response.citations)},
                lambda: evaluate_citations(state.rag_response),
            )
            if citation_generation_issue:
                state.citation_verification = {
                    **state.citation_verification,
                    "passed": False,
                    "issues": [
                        "One or more provider statements did not match a retrieved chunk and were discarded."
                    ],
                    "explanation": "Citation verification failed; unsupported output was discarded.",
                }
            claim_check = detect_unsupported_claims(state.rag_response)
            if (
                not state.citation_verification["passed"]
                or claim_check["requires_human_review"]
            ):
                state.decision = FinalDecision.HUMAN_REVIEW
                state.decision_reason = (
                    "Citation or evidence verification requires human review."
                )

            state.confidence = execute(
                "calculate_confidence",
                {"citation_count": len(state.rag_response.citations)},
                lambda: calculate_confidence(state.rag_response.citations),
            )
            if state.rag_response.refusal_reason:
                state.decision = FinalDecision.REFUSE
                state.decision_reason = state.rag_response.refusal_reason
            elif state.decision != FinalDecision.HUMAN_REVIEW:
                state.decision = FinalDecision.ANSWER
                state.decision_reason = (
                    "Answer passed retrieval, citation, and evidence checks."
                )
        except _WorkflowFailure:
            pass

        # Route and return are explicit terminal states. Remaining computational
        # states after an early refusal/error are recorded as skipped, never retried.
        completed_names = {step.name for step in steps}
        for name in STATE_NAMES:
            if name not in completed_names and name not in (
                "decide_route",
                "return_response",
            ):
                steps.append(
                    WorkflowStep(
                        name,
                        {},
                        "Not run because an earlier state ended the workflow.",
                        "skipped",
                        0,
                    )
                )

        decision_input = {"decision": state.decision.value if state.decision else None}
        steps.append(
            WorkflowStep(
                "decide_route",
                decision_input,
                state.decision.value if state.decision else "ERROR",
                "success",
                0,
            )
        )
        final_decision = state.decision or FinalDecision.ERROR
        if final_decision == FinalDecision.ERROR and state.error is None:
            state.error = ErrorDetails(
                "workflow", "decide_route", "Workflow ended without a valid decision."
            )
        answer = (
            state.rag_response.answer
            if state.rag_response
            else (
                "I can’t answer from the indexed evidence."
                if final_decision == FinalDecision.REFUSE
                else "The workflow could not safely complete this request."
            )
        )
        steps.append(
            WorkflowStep(
                "return_response",
                {"decision": final_decision.value},
                answer,
                "success",
                0,
            )
        )
        steps.sort(key=lambda step: STATE_NAMES.index(step.name))
        trace = WorkflowTrace(
            tuple(steps),
            max(0, round((perf_counter() - started) * 1000)),
            MAX_WORKFLOW_STEPS,
        )
        response = state.rag_response
        citations = (
            [asdict(citation) for citation in response.citations] if response else []
        )
        sources = [
            {
                key: chunk.get(key)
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
            for chunk in state.retrieved_chunks
        ]
        verification = state.citation_verification or {
            "passed": False,
            "explanation": "No answer claims were generated for verification.",
        }
        result = AgentRunResult(
            question=normalized,
            decision=final_decision,
            answer=answer,
            confidence=state.confidence,
            citations=citations,
            retrieved_sources=sources,
            citation_verification=verification,
            security_check=state.security_check,
            human_review_reason=state.decision_reason
            if final_decision == FinalDecision.HUMAN_REVIEW
            else None,
            refusal_reason=state.decision_reason
            if final_decision == FinalDecision.REFUSE
            else None,
            error=state.error,
            trace=trace,
        )
        if self.observer is not None:
            self.observer.record_workflow_run(result)
        return result
