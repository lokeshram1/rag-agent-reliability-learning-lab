"""Load the repository's learner-facing lessons and portfolio summary."""

from pathlib import Path

LESSONS = (
    (
        "01-project-overview.md",
        "Project overview and business problem",
        "Tour the problem, architecture, and application sections.",
        "application-health",
    ),
    (
        "02-what-is-rag.md",
        "What is RAG?",
        "Follow a question from retrieval to a grounded response.",
        "grounded-rag-chat",
    ),
    (
        "03-ingestion-chunking.md",
        "Document ingestion and chunking",
        "Turn a supported file into searchable chunks.",
        "document-ingestion",
    ),
    (
        "04-embeddings-vector-search.md",
        "Embeddings and vector search",
        "Compare query wording, top-k, and vector scores.",
        "retrieval-explorer",
    ),
    (
        "05-grounded-answering.md",
        "Grounded question answering",
        "Inspect a demo answer beside its supporting text.",
        "grounded-rag-chat",
    ),
    (
        "06-citations-refusals.md",
        "Citations and evidence-based refusals",
        "Compare a supported answer with an evidence-based refusal.",
        "grounded-rag-chat",
    ),
    (
        "07-rag-evaluation.md",
        "RAG evaluation",
        "Run and interpret the fixed benchmark.",
        "evaluation-dashboard",
    ),
    (
        "08-hallucination-detection.md",
        "Hallucination detection",
        "Inspect claim-level support and review flags.",
        "evaluation-dashboard",
    ),
    (
        "09-prompt-injection-security.md",
        "Prompt injection and security testing",
        "Test common attacks and early refusal behavior.",
        "security-testing",
    ),
    (
        "10-agent-workflows.md",
        "Reliable agent workflows",
        "Read answer and refusal routes in the state trace.",
        "agent-workflow",
    ),
    (
        "11-observability-tracing.md",
        "Observability and tracing",
        "Review run summaries and step timing.",
        "observability-dashboard",
    ),
    (
        "12-human-review.md",
        "Human review",
        "Complete a demo review and inspect its history.",
        "human-review-queue",
    ),
    (
        "13-project-limitations.md",
        "Project limitations",
        "Separate educational checks from production controls.",
        "observability-dashboard",
    ),
    (
        "14-portfolio-interview.md",
        "Final portfolio and interview explanation",
        "Rehearse the demo and explain your own contribution.",
        "portfolio-summary",
    ),
)

COMPLETION_CHECKLIST = (
    "I can explain the problem and architecture.",
    "I demonstrated grounded retrieval and citations.",
    "I inspected evaluation and security results.",
    "I reviewed an agent trace and decision route.",
    "I understand telemetry privacy and demo review limits.",
    "My portfolio summary reflects work I personally completed.",
)


def load_lessons(project_root: Path) -> list[dict[str, str]]:
    """Read lesson Markdown safely from the checked-in learning-guide folder."""
    guide_root = Path(project_root) / "docs" / "learning-guide"
    lessons = []
    for filename, title, description, section in LESSONS:
        path = guide_root / filename
        lessons.append(
            {
                "filename": filename,
                "title": title,
                "description": description,
                "app_section": section,
                "content": path.read_text(encoding="utf-8"),
            }
        )
    return lessons


def load_portfolio_summary(project_root: Path) -> str:
    """Read the portfolio summary template from project documentation."""
    return (Path(project_root) / "docs" / "portfolio-summary.md").read_text(
        encoding="utf-8"
    )
