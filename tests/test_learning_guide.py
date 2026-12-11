"""Checks lesson content, project documents, and Learning Guide UI rendering."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.learning_guide import COMPLETION_CHECKLIST, LESSONS, load_lessons

ROOT = Path(__file__).parents[1]
LESSON_SECTIONS = (
    "Learning objective",
    "Beginner-friendly explanation",
    "Technical explanation",
    "Hands-on task",
    "Expected result",
    "Evidence or screenshot requirement",
    "Common errors",
    "Troubleshooting guidance",
    "Reflection question",
    "Completion checklist",
)


def test_all_learning_guide_lessons_exist_and_have_required_sections():
    lessons = load_lessons(ROOT)
    assert len(lessons) == 14
    for lesson in lessons:
        content = lesson["content"]
        assert content.startswith("# Lesson ")
        assert all(f"## {section}" in content for section in LESSON_SECTIONS)
        assert lesson["title"] in content


def test_required_project_documentation_exists_and_has_sections():
    required = {
        "architecture.md": ("## Overview", "## Components", "## Data flow"),
        "technical-design.md": (
            "## Runtime",
            "## Ingestion and retrieval",
            "## Observability and review",
        ),
        "security-model.md": (
            "## Scope and assets",
            "## Trust boundaries",
            "## Limitations and responsible use",
        ),
        "evaluation-methodology.md": ("## Dataset", "## Measures", "## Limitations"),
        "demo-script.md": (
            "## Shared two-minute flow",
            "## Audience framing",
            "Technical hiring manager",
            "Nontechnical hiring manager",
            "NextWork team member",
        ),
        "interview-guide.md": (
            "## Why did you build this project?",
            "## How does the RAG pipeline work?",
            "## What would you change for production?",
        ),
        "known-limitations.md": (
            "## Model and retrieval",
            "## Evaluation and security",
            "## Operations and privacy",
        ),
        "contribution-guide.md": (
            "## Scope",
            "## Good contribution ideas",
            "## NextWork contribution idea",
        ),
        "portfolio-summary.md": (
            "## Problem solved",
            "## System architecture",
            "## Technologies used",
            "## Reliability features",
            "## Security features",
            "## Evaluation results",
            "## Limitations",
            "## Possible future improvements",
        ),
    }
    for filename, sections in required.items():
        path = ROOT / "docs" / filename
        assert path.is_file()
        content = path.read_text(encoding="utf-8")
        assert all(section in content for section in sections), filename


def test_demo_script_has_presenter_timing_and_three_audiences():
    content = (ROOT / "docs" / "demo-script.md").read_text(encoding="utf-8")
    assert "0:00–0:20" in content
    assert "2:00" in content
    assert "Technical hiring manager" in content
    assert "Nontechnical hiring manager" in content
    assert "NextWork team member" in content


def test_learning_guide_rendering_and_portfolio_summary_in_streamlit(
    monkeypatch, tmp_path
):
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app = AppTest.from_file(ROOT / "app.py").run(timeout=60)

    assert not app.exception
    headers = {element.value for element in app.header}
    assert "Learning Guide" in headers
    assert "Portfolio Summary" in headers
    assert any(element.label == "Open a lesson" for element in app.selectbox)
    assert len(
        [element for element in app.checkbox if element.label.startswith("Lesson ")]
    ) == len(LESSONS)
    assert len(COMPLETION_CHECKLIST) == 6
    assert any(
        "Project overview and business problem" in element.value
        for element in app.markdown
    )
    assert any("My contribution" in element.value for element in app.markdown)
