"""Browser-app startup and repository deployment-readiness checks."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parents[1]


def test_deployment_artifacts_and_runtime_dependencies_exist():
    for path in (
        ROOT / "app.py",
        ROOT / "requirements.txt",
        ROOT / ".streamlit" / "config.toml",
        ROOT / "DEPLOYMENT.md",
        ROOT / "FINAL_DEMO_SCRIPT.md",
        ROOT / "PORTFOLIO_SUMMARY.md",
        ROOT / "PROJECT_CHECKLIST.md",
    ):
        assert path.is_file(), path
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "streamlit==" in requirements
    assert "chromadb==" in requirements
    assert "PyMuPDF==" in requirements
    config = (ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    assert "maxUploadSize = 10" in config


def test_gitignore_covers_runtime_databases_and_secrets():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for entry in (
        ".env",
        ".data/",
        ".chroma/",
        "*.sqlite3",
        "*.db",
        ".streamlit/secrets.toml",
    ):
        assert entry in ignored


def test_clean_app_startup_and_section_navigation(monkeypatch, tmp_path):
    monkeypatch.setenv("RAG_LAB_DATA_DIR", str(tmp_path / "app-data"))
    app = AppTest.from_file(ROOT / "app.py").run(timeout=60)

    assert not app.exception
    assert any("Application is running" in item.value for item in app.success)
    expected_sections = {
        "Application health",
        "Document ingestion",
        "Retrieval explorer",
        "Grounded RAG Chat",
        "Evaluation Dashboard",
        "Security Testing",
        "Agent Workflow",
        "Observability Dashboard",
        "Human Review Queue",
        "Learning Guide",
        "Portfolio Summary",
    }
    assert expected_sections <= {item.value for item in app.header}
    assert any(item.label.startswith("Run Details") for item in app.expander)
    tab_labels = [item.label for item in app.get("tab")]
    assert tab_labels == [
        "Try the assistant",
        "Test reliability",
        "Observe and review",
        "Learn and present",
    ]
    sidebar_text = " ".join(item.value for item in app.get("markdown"))
    assert "How to use this lab" in " ".join(item.value for item in app.title)
    homepage_text = " ".join(item.value for item in app.markdown)
    assert any(
        "Can an AI answer from your documents" in item.value for item in app.subheader
    )
    assert "The problem it helps you explore" in homepage_text
    assert "For nontechnical visitors" in homepage_text
    assert "For technical learners" in homepage_text
    assert "supported by sources" in homepage_text
    assert "documents do not support them" in homepage_text
    assert any(item.value == "Recommended first run" for item in app.subheader)
    assert "Try a document question" in sidebar_text
    assert "Test reliability" in sidebar_text
