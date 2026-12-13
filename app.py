"""Streamlit entry point for the RAG and Agent Reliability Learning Lab."""

import os
from pathlib import Path

import streamlit as st

from src.agent_workflow import AgentWorkflow
from src.database import initialize_database, load_demo_documents
from src.demo_answer_provider import DemoGroundedAnswerProvider
from src.document_ingestion import (
    DocumentIngestionError,
    DocumentIngestionService,
    DuplicateDocumentError,
)
from src.evaluation_report import evaluation_report_json
from src.evaluation_runner import EvaluationRunner
from src.learner_sample import (
    SAMPLE_DOCUMENT_FILENAME,
    SAMPLE_QUESTION_OPTIONS,
    UNSUPPORTED_SAMPLE_QUESTION,
    ensure_official_sample,
    find_official_sample,
    is_official_sample_content,
    is_official_sample_document,
    load_sample_bytes,
)
from src.learning_guide import (
    COMPLETION_CHECKLIST,
    load_lessons,
    load_portfolio_summary,
)
from src.observability import ObservabilityService
from src.rag_pipeline import RAGPipeline
from src.retrieval import RetrievalService
from src.security_testing import SecurityTestRunner, security_report_json
from src.vector_store import build_collection
from src.workspace import session_workspace_directory

ROOT = Path(__file__).parent


def safe_error_message(context: str, error: Exception) -> str:
    """Show a stable error category without leaking paths or input contents."""
    return f"{context} ({type(error).__name__}). Check the app logs for details."


def get_observability_service() -> ObservabilityService:
    """Open the local telemetry store, with a directory override for tests."""
    data_directory = get_data_directory()
    return ObservabilityService(data_directory / "observability.sqlite3")


def get_data_directory() -> Path:
    """Resolve this browser session's workspace (or an explicit test override)."""
    override = os.environ.get("RAG_LAB_DATA_DIR")
    if override:
        # Explicit override keeps AppTest databases isolated and predictable.
        return Path(override)
    return session_workspace_directory(ROOT / ".data", st.session_state)


def get_vector_directory() -> Path:
    """Keep uploaded vectors beside the SQLite workspace for this session."""
    override = os.environ.get("RAG_LAB_DATA_DIR")
    if override:
        return Path(override) / "chroma"
    return get_data_directory() / "chroma"


@st.cache_resource
def get_services(database_path: str, vector_path: str) -> tuple[int, object]:
    """Initialize local demo services once per Streamlit process."""
    database_path = Path(database_path)
    initialize_database(database_path)
    documents = load_demo_documents(database_path)
    collection = build_collection(documents, Path(vector_path))
    return len(documents), collection


@st.cache_resource
def get_evaluation_pipeline(database_path: str) -> RAGPipeline:
    """Build a repeatable demo-only evaluator, independent of uploaded files."""
    demo_documents = load_demo_documents(Path(database_path))
    demo_collection = build_collection(demo_documents)
    return RAGPipeline(RetrievalService(demo_collection), DemoGroundedAnswerProvider())


st.set_page_config(
    page_title="RAG and Agent Reliability Learning Lab",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.markdown(
    """<style>
    .block-container { max-width: 1320px; padding: 1.1rem 1.2rem 3rem; }
    h1 { line-height: 1.08; letter-spacing: -0.035em; margin-bottom: 0.4rem; }
    h2, h3 { line-height: 1.2; letter-spacing: -0.018em; margin-top: 1.2rem; margin-bottom: 0.55rem; }
    [data-testid="stMarkdownContainer"] p { line-height: 1.55; margin-bottom: 0.65rem; }
    [data-testid="stCaptionContainer"] { line-height: 1.45; color: #716f6b; }
    .project-nav { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: 0.8rem 1rem; margin: 0.1rem 0 1.5rem; border: 1px solid #e7e2dc; border-radius: 1.35rem; background: rgba(255, 254, 252, 0.94); box-shadow: 0 8px 24px rgba(38, 32, 24, 0.045); }
    .project-brand { display: inline-flex; align-items: center; gap: 0.65rem; color: #201f1c; font-size: 1.12rem; font-weight: 750; letter-spacing: -0.025em; text-decoration: none; white-space: nowrap; }
    .project-brand-mark { display: inline-flex; width: 2.1rem; height: 2.1rem; align-items: center; justify-content: center; border: 1.5px solid #24231f; border-radius: 50%; font-size: 1rem; }
    .project-nav-help { padding: 0.68rem 1.1rem; border: 1px solid #d9d3cc; border-radius: 999px; background: #fffefa; color: #4f4b46 !important; font-weight: 550; text-decoration: none; white-space: nowrap; box-shadow: 0 2px 4px rgba(30, 25, 20, 0.07); }
    .project-nav-demo { padding: 0.68rem 1rem; border-radius: 999px; background: #191919; color: #fff; font-size: 0.8rem; font-weight: 700; letter-spacing: 0.045em; white-space: nowrap; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) { overflow: hidden; border: 0; border-radius: 1.6rem; background: radial-gradient(ellipse at 16% 8%, rgba(238, 247, 237, 0.55), transparent 34%), radial-gradient(ellipse at 88% 18%, rgba(207, 218, 193, 0.35), transparent 33%), linear-gradient(128deg, #70887a 0%, #9cad91 48%, #aaa995 100%); box-shadow: 0 18px 48px rgba(43, 51, 40, 0.14); }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) > div { padding: clamp(1.4rem, 4vw, 3.2rem); }
    .featured-project-label { display: inline-flex; align-items: center; padding: 0.48rem 0.85rem; border-radius: 999px; background: rgba(255, 254, 250, 0.9); color: #494941; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) h1,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) h3,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) p,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) [data-testid="stCaptionContainer"] { color: #fffefa; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) h1 { margin-top: 1.15rem; font-size: clamp(2.15rem, 5.2vw, 4.15rem); max-width: 950px; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) h3 { margin-top: 0.85rem; font-size: clamp(1.2rem, 2.25vw, 1.8rem); max-width: 1000px; }
    .featured-project-copy { max-width: 760px; font-size: 1.05rem; }
    .featured-project-meta { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 1.1rem; }
    .featured-project-meta span { padding: 0.48rem 0.8rem; border: 1px solid rgba(255,255,255,0.62); border-radius: 999px; color: #fffefa; font-size: 0.78rem; font-weight: 600; }
    [data-testid="stTabs"] { margin-top: 0.8rem; }
    [data-testid="stTabs"] [role="tablist"] { gap: 0.45rem; border: 0; overflow: visible; }
    [data-testid="stTabs"] button[role="tab"] { min-height: 2.55rem; padding: 0.55rem 1rem; border: 1px solid #e3ded8; border-radius: 999px; background: #f4f1ed; color: #6a6762; font-size: 0.82rem; font-weight: 650; letter-spacing: 0.035em; text-transform: uppercase; }
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] { border-color: #171717; background: #171717; color: #fff; }
    [data-testid="stExpander"] { background: #fffefa; border: 1px solid #e9e4de; border-radius: 0.9rem; }
    [data-testid="stAlert"] { border-radius: 0.85rem; }
    [data-testid="stMetric"] { background: #fffefa; border: 1px solid #e9e4de; border-radius: 0.9rem; padding: 0.9rem 1rem; }
    .stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button { min-height: 2.7rem; border-radius: 999px; font-weight: 650; transition: transform 120ms ease, box-shadow 120ms ease; }
    .stButton > button[kind="primary"] { box-shadow: 0 4px 12px rgba(20, 20, 20, 0.12); }
    .stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-1px); }
    .learning-step { color: #393832; font-size: 0.9rem; font-weight: 650; }
    .learning-step span { display: inline-block; margin-right: 0.4rem; color: #728a75; font-size: 0.76rem; letter-spacing: 0.06em; }
    [data-testid="stHorizontalBlock"] > [data-testid="column"]:has(.learning-step) { padding: 0.85rem 0.8rem; border: 1px solid #e8e3dc; border-radius: 0.85rem; background: #fffefa; }
    @media (max-width: 700px) {
      .block-container { padding: 0.75rem 0.85rem 2rem; }
      .project-nav { gap: 0.5rem; padding: 0.6rem; border-radius: 1rem; }
      .project-brand { font-size: 0.93rem; gap: 0.4rem; }
      .project-brand-mark { width: 1.8rem; height: 1.8rem; }
      .project-nav-help { padding: 0.55rem 0.65rem; font-size: 0.78rem; }
      .project-nav-demo { padding: 0.55rem 0.65rem; font-size: 0.7rem; }
      [data-testid="stTabs"] [role="tablist"] { flex-wrap: wrap; }
      [data-testid="stTabs"] button[role="tab"] { flex: 1 1 43%; justify-content: center; white-space: normal; }
      [data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: 0.55rem; }
      [data-testid="stHorizontalBlock"] > [data-testid="column"] { flex: 1 1 44% !important; min-width: 44% !important; }
      div[data-testid="stVerticalBlockBorderWrapper"]:has(.featured-project-label) > div { padding: 1.3rem; }
    }
    @media (max-width: 430px) {
      .project-nav-help { display: none; }
      .project-nav { justify-content: space-between; }
      [data-testid="stHorizontalBlock"] > [data-testid="column"] { flex-basis: 100% !important; min-width: 100% !important; }
    }
    </style>""",
    unsafe_allow_html=True,
)
if st.session_state.pop("clear_sample_question_on_reset", False):
    st.session_state.pop("sample_question_choice", None)
    st.session_state.pop("rag_question_input", None)
st.markdown(
    """<nav class="project-nav" aria-label="Project navigation">
      <a class="project-brand" href="#top">
        <span class="project-brand-mark" aria-hidden="true">R</span>
        <span>RAG LAB</span>
      </a>
      <a class="project-nav-help" href="#recommended-first-run">Not sure where to start?</a>
      <span class="project-nav-demo">DEMO MODE</span>
    </nav>""",
    unsafe_allow_html=True,
)
with st.container(border=True):
    st.markdown(
        '<span class="featured-project-label">Featured learning project · Beginner friendly</span>',
        unsafe_allow_html=True,
    )
    st.title("RAG and Agent Reliability Learning Lab")
    st.subheader(
        "Can this document assistant answer only from evidence—and show its sources?"
    )
    st.markdown(
        '<p class="featured-project-copy">Ask about a document, inspect the evidence, and see when an answer should be refused.</p>',
        unsafe_allow_html=True,
    )
    st.markdown(
        """<div class="featured-project-meta">
          <span>NO API KEY</span><span>HANDS-ON DEMO</span><span>RAG + AGENTS</span>
        </div>""",
        unsafe_allow_html=True,
    )

st.markdown(
    "**The problem:** AI answers can sound confident without being supported by the "
    "documents people rely on. This lab makes retrieval, evidence, and refusal "
    "behavior visible and testable."
)
st.subheader("Recommended first run", anchor="recommended-first-run")
st.info(
    "Start in **Try the assistant**: load the sample, ask a question, and check its source."
)
step_columns = st.columns(4, gap="small")
for column, number, label in zip(
    step_columns,
    ("01", "02", "03", "04"),
    ("Start with sample", "Ask a question", "Check the evidence", "Test a refusal"),
    strict=True,
):
    column.markdown(
        f'<div class="learning-step"><span>{number}</span>{label}</div>',
        unsafe_allow_html=True,
    )

with st.sidebar:
    st.title("How to use this lab")
    st.markdown(
        "1. Try a document question.\n2. Test reliability.\n3. Review and learn."
    )

st.header("Application health")
document_service = None
try:
    app_database_path = get_data_directory() / "learning_lab.sqlite3"
    document_count, vector_collection = get_services(
        str(app_database_path), str(get_vector_directory())
    )
    document_service = DocumentIngestionService(app_database_path, vector_collection)
    retrieval_service = RetrievalService(vector_collection)
    rag_pipeline = RAGPipeline(retrieval_service, DemoGroundedAnswerProvider())
    st.success("Application is running · Demo services are ready")
    left, right = st.columns(2)
    left.metric("SQLite demo documents", document_count)
    right.metric("Vector index", "Ready")
    st.caption(f"Indexed records: {vector_collection.count()}")
except Exception as exc:  # noqa: BLE001 - health UI must report initialization failures.
    st.error(
        safe_error_message(
            "Application started, but a demo service could not initialize", exc
        )
    )

if document_service:
    try_tab, reliability_tab, observe_tab, learn_tab = st.tabs(
        [
            "Try the assistant",
            "Test reliability",
            "Observe and review",
            "Learn and present",
        ]
    )
    with try_tab:
        st.caption("Ask about a document and inspect the passage behind the answer.")
        st.caption(
            "This browser session has its own demo workspace. Other visitors' uploads "
            "and review history are stored separately; Reset demo workspace affects "
            "only this session. This is demo isolation, not production authentication."
        )
        st.header("Start with the preloaded sample")
        st.write(
            "A sample learning document is already included with this application. "
            "You can load it with one click, or download it and upload it yourself "
            "to understand the document-ingestion workflow."
        )
        preload_column, download_column = st.columns(2)
        with preload_column:
            if st.button("Start with sample", type="primary", use_container_width=True):
                try:
                    _, created = ensure_official_sample(document_service)
                    st.session_state["learner_sample_status"] = (
                        "The preloaded sample is ready. Choose a question below to test it."
                        if created
                        else "The official learner sample is already available. Choose a question below to test it."
                    )
                except Exception as exc:  # noqa: BLE001 - report safe sample-load failures.
                    st.error(
                        safe_error_message(
                            "The learner sample could not be loaded", exc
                        )
                    )
        with download_column:
            st.download_button(
                "Download sample document",
                data=load_sample_bytes(),
                file_name=SAMPLE_DOCUMENT_FILENAME,
                mime="text/markdown",
                use_container_width=True,
            )
        if st.session_state.get("learner_sample_status"):
            st.success(st.session_state.pop("learner_sample_status"))
        st.markdown(
            "**Suggested path:** Start with the sample → choose a question → check its "
            "citation → try the unsupported example. Upload your own file whenever you're ready."
        )

        with st.expander("Upload or manage documents (optional)"):
            st.header("Document ingestion")
            st.caption("PDF, Markdown, TXT, or JSON · up to 10 MB per file.")
            st.write(
                "We'll extract the text, split it into chunks, and index it for questions."
            )
            uploaded_files = st.file_uploader(
                "Choose documents",
                type=["pdf", "md", "txt", "json"],
                accept_multiple_files=True,
                help="Supported types: PDF, Markdown, TXT, and JSON. Maximum size: 10 MB each.",
            )
            if st.button("Index uploaded documents", disabled=not uploaded_files):
                progress = st.progress(0, text="Preparing documents…")
                upload_messages = []
                for index, uploaded_file in enumerate(uploaded_files, start=1):
                    try:
                        file_bytes = uploaded_file.getvalue()
                        official_sample = is_official_sample_content(file_bytes)
                        result = document_service.ingest(uploaded_file.name, file_bytes)
                        if official_sample:
                            upload_messages.append(
                                (
                                    "success",
                                    (
                                        "The official learner sample was recognized and indexed. "
                                        "Choose a sample question below to test it."
                                    ),
                                )
                            )
                        else:
                            upload_messages.append(
                                (
                                    "success",
                                    (
                                        f"Indexed {result['document_name']}: "
                                        f"{result['chunk_count']} chunks."
                                    ),
                                )
                            )
                    except DuplicateDocumentError as exc:
                        if is_official_sample_content(uploaded_file.getvalue()):
                            upload_messages.append(
                                (
                                    "success",
                                    (
                                        "The official learner sample is already available. "
                                        "Choose a question below to test it."
                                    ),
                                )
                            )
                        else:
                            upload_messages.append(
                                (
                                    "error",
                                    f"Could not index {uploaded_file.name}: {exc}",
                                )
                            )
                    except DocumentIngestionError as exc:
                        upload_messages.append(
                            ("error", f"Could not index {uploaded_file.name}: {exc}")
                        )
                    except Exception as exc:  # noqa: BLE001 - show safe per-file errors.
                        upload_messages.append(
                            (
                                "error",
                                safe_error_message(
                                    f"Could not index {uploaded_file.name}", exc
                                ),
                            )
                        )
                    progress.progress(
                        index / len(uploaded_files),
                        text=f"Processed {index} of {len(uploaded_files)}",
                    )
                st.session_state["upload_status_messages"] = upload_messages
                # Refresh the source filter and sample-question selector after indexing.
                st.rerun()

            for level, message in st.session_state.pop("upload_status_messages", []):
                if level == "success":
                    st.success(message)
                else:
                    st.error(message)

            st.subheader("Indexed documents")
            indexed_documents = document_service.list_documents()
            if not indexed_documents:
                st.info(
                    "No uploaded documents yet. Start with the sample or add a file above."
                )
            for document in indexed_documents:
                with st.container(border=True):
                    details, action = st.columns([5, 1])
                    details.markdown(
                        f"**{document['document_name']}** · {document['file_type'].upper()}"
                    )
                    if is_official_sample_document(document):
                        details.caption("Official learner sample")
                    details.caption(
                        f"{document['chunk_count']} chunks · uploaded {document['uploaded_at']}"
                    )
                    if action.button("Remove", key=f"remove-{document['id']}"):
                        try:
                            if document_service.remove(document["id"]):
                                st.success(f"Removed {document['document_name']}.")
                                st.rerun()
                        except Exception as exc:  # noqa: BLE001 - report per-document UI failures.
                            st.error(
                                safe_error_message(
                                    "Could not remove the indexed document", exc
                                )
                            )

        sources = retrieval_service.list_sources()
        source_options = {"All documents": None}
        for source in sources:
            label = (
                f"{source['document_name']} · {source['source_type']} · "
                f"{source['document_id'][:8]}"
            )
            source_options[label] = source["document_id"]

        st.header("Grounded RAG Chat")
        st.caption(
            "Choose or enter a question, then inspect the answer and its source."
        )
        st.info("Deterministic educational demo — no generative LLM is used.")
        official_sample = find_official_sample(document_service)
        if official_sample:

            def choose_sample_question() -> None:
                selected_question = st.session_state.get("sample_question_choice")
                if selected_question in SAMPLE_QUESTION_OPTIONS:
                    st.session_state["rag_question_input"] = (
                        UNSUPPORTED_SAMPLE_QUESTION
                        if selected_question.startswith("Unsupported example:")
                        else selected_question
                    )

            st.markdown("**Choose a sample question**")
            st.caption(
                "The supported questions are answered by the sample document. The "
                "unsupported question demonstrates how the assistant refuses instead "
                "of inventing an answer."
            )
            st.selectbox(
                "Choose a sample question",
                options=("Choose a question…", *SAMPLE_QUESTION_OPTIONS),
                key="sample_question_choice",
                on_change=choose_sample_question,
            )
        else:
            st.info(
                "Click **Start with sample** above for the guided questions. You can "
                "also ask about the included demo documents."
            )
        rag_question = st.text_input(
            "Question",
            placeholder="Choose an example or ask your own question",
            key="rag_question_input",
        )
        with st.expander("Advanced answer options"):
            rag_top_k = st.slider(
                "Retrieved passages", min_value=1, max_value=10, value=5
            )
            rag_selected_source = st.selectbox(
                "Limit to a document", list(source_options), key="rag_document_filter"
            )
        if st.button("Ask question", type="primary", use_container_width=True):
            try:
                with st.spinner(
                    "Retrieving evidence and preparing a grounded response…"
                ):
                    st.session_state["rag_response"] = rag_pipeline.answer(
                        rag_question,
                        top_k=rag_top_k,
                        document_id=source_options[rag_selected_source],
                    )
            except Exception as exc:  # noqa: BLE001 - show pipeline failures in the UI.
                st.session_state.pop("rag_response", None)
                st.error(
                    safe_error_message(
                        "The grounded response could not be created", exc
                    )
                )

        if "rag_response" in st.session_state:
            response = st.session_state["rag_response"]
            st.caption(f"Response mode: {response.response_mode}")
            if response.refusal_reason:
                st.warning(f"{response.answer} {response.refusal_reason}")
                st.caption(
                    "Next, load the sample and choose a supported question, or index a "
                    "document that contains the information you need."
                )
            else:
                st.markdown(response.answer)
                if response.citations:
                    source = response.citations[0]
                    source_location = (
                        f" · page {source.page_number}"
                        if source.page_number is not None
                        else ""
                    )
                    st.caption(
                        f"Key source: {source.document_name}{source_location} · "
                        f"chunk {source.chunk_index}. Open citations to check the evidence."
                    )
                    st.write(source.excerpt)
                st.caption(
                    "This answer is drawn from retrieved text. Check the citation, then try the unsupported example to see when evidence is missing."
                )
            with st.expander("Response details"):
                if response.confidence is None:
                    st.caption(
                        "Illustrative confidence: unavailable (no cited evidence)."
                    )
                else:
                    st.metric(
                        "Illustrative evidence confidence", f"{response.confidence:.0%}"
                    )
                st.caption(f"Pipeline latency: {response.latency_ms} ms")

            with st.expander(f"Citations ({len(response.citations)})"):
                if not response.citations:
                    st.write(
                        "No citations were used because the pipeline refused to answer."
                    )
                for citation in response.citations:
                    location = (
                        f"page {citation.page_number}, "
                        if citation.page_number is not None
                        else ""
                    )
                    st.markdown(
                        f"**[{citation.citation_id}] {citation.document_name}** · "
                        f"{location}chunk {citation.chunk_index} · "
                        f"document ID `{citation.document_id}`"
                    )
                    st.write(citation.excerpt)

            with st.expander(f"Retrieved context ({len(response.retrieved_chunks)})"):
                if not response.retrieved_chunks:
                    st.write("No source chunks were retrieved.")
                for chunk in response.retrieved_chunks:
                    location = (
                        f"page {chunk['page_number']}, "
                        if chunk["page_number"] is not None
                        else ""
                    )
                    st.markdown(
                        f"**{chunk['document_name']}** · {location}"
                        f"chunk {chunk['chunk_index']} · "
                        f"similarity {chunk['similarity_formatted']}"
                    )
                    st.write(chunk["matching_text"])

        st.divider()
        with st.expander("Explore demo similarity search"):
            st.header("Demo similarity search")
            st.caption(
                "This teaching search compares deterministic token-hash vectors and ranks source "
                "chunks. It is a simple similarity-search demo, not a trained semantic search model."
            )
            search_query = st.text_input(
                "Search query",
                placeholder="e.g., How should an agent use tools safely?",
            )
            top_k = st.slider("Top-k results", min_value=1, max_value=10, value=5)
            selected_source = st.selectbox(
                "Optional document filter", list(source_options)
            )
            if st.button("Search documents"):
                if not search_query.strip():
                    st.session_state["retrieval_results"] = []
                    st.warning("Enter a search query to find relevant source text.")
                else:
                    try:
                        with st.spinner("Searching indexed documents…"):
                            st.session_state["retrieval_results"] = (
                                retrieval_service.search(
                                    search_query,
                                    top_k=top_k,
                                    document_id=source_options[selected_source],
                                )
                            )
                    except Exception as exc:  # noqa: BLE001 - surface retrieval errors in the UI.
                        st.session_state["retrieval_results"] = []
                        st.error(
                            safe_error_message("Search could not be completed", exc)
                        )

            if "retrieval_results" in st.session_state:
                results = st.session_state["retrieval_results"]
                if results:
                    st.write(f"Found {len(results)} relevant result(s).")
                    st.caption("Open a result to read its source passage and metadata.")
                    for result in results:
                        title = (
                            f"{result['document_name']} · similarity "
                            f"{result['similarity_formatted']}"
                        )
                        with st.expander(title):
                            st.write(result["matching_text"])
                            page = (
                                f" · page {result['page_number']}"
                                if result["page_number"] is not None
                                else ""
                            )
                            st.caption(
                                f"Cosine similarity: {result['similarity_formatted']} · "
                                f"cosine distance: {result['distance_formatted']} · "
                                f"source: {result['source_type']} ({result['file_type']}) · "
                                f"chunk: {result['chunk_index']}{page} · "
                                f"document ID: {result['document_id']}"
                            )
                else:
                    st.info(
                        "No relevant results found. Try a sample question, use different wording, or clear the document filter."
                    )

    with reliability_tab:
        st.caption(
            "Run the fixed demo evaluation and security probes, then inspect agent decisions."
        )
        st.header("Evaluation Dashboard")
        st.caption(
            "Run the fixed benchmark on the included demo documents. It covers 12 curated "
            "cases; scores are educational and are not production quality guarantees."
        )
        st.caption("Uploaded documents do not change benchmark results.")
        evaluation_pipeline = get_evaluation_pipeline(str(app_database_path))
        evaluation_runner = EvaluationRunner(
            evaluation_pipeline, ROOT / "sample_data" / "rag_evaluation_cases.json"
        )
        if st.button("Run evaluation", type="primary", use_container_width=True):
            try:
                with st.spinner("Running the deterministic evaluation cases…"):
                    st.session_state["evaluation_report"] = evaluation_runner.run()
            except Exception as exc:  # noqa: BLE001 - show evaluation failures in the UI.
                st.session_state.pop("evaluation_report", None)
                st.error(safe_error_message("Evaluation could not be completed", exc))

        if "evaluation_report" in st.session_state:
            report = st.session_state["evaluation_report"]
            metrics = report["metrics"]
            totals = st.columns(3)
            totals[0].metric("Total test cases", report["total_test_cases"])
            totals[1].metric("Passed tests", report["passed_tests"])
            totals[2].metric("Failed tests", report["failed_tests"])
            st.subheader("Fixed demo benchmark")
            st.metric(
                "Overall score · 12 curated cases", f"{report['overall_score']:.1%}"
            )

            st.caption(
                "Scores use curated cases and configured text checks, not a production "
                "quality guarantee. Open a case to see its checks and result."
            )
            with st.expander("Detailed evaluation scores"):
                score_columns = st.columns(4)
                score_columns[0].metric(
                    "Retrieval score", f"{metrics['retrieval_score']:.1%}"
                )
                score_columns[1].metric(
                    "Citation score", f"{metrics['citation_score']:.1%}"
                )
                score_columns[2].metric(
                    "Evidence-coverage score",
                    f"{metrics['evidence_coverage_score']:.1%}",
                )
                score_columns[3].metric(
                    "Refusal accuracy", f"{metrics['refusal_accuracy']:.1%}"
                )
                extra_columns = st.columns(4)
                extra_columns[0].metric(
                    "Unsupported-claim score",
                    f"{metrics['unsupported_claim_score']:.1%}",
                )
                extra_columns[1].metric(
                    "Confidence behavior", f"{metrics['confidence_behavior_score']:.1%}"
                )
                extra_columns[2].metric(
                    "Average latency", f"{metrics['average_latency_ms']:.1f} ms"
                )
                extra_columns[3].metric(
                    "Average retrieved chunks",
                    f"{metrics['average_retrieved_chunks']:.1f}",
                )
            st.download_button(
                "Download JSON evaluation report",
                data=evaluation_report_json(report),
                file_name="rag-evaluation-report.json",
                mime="application/json",
            )
            st.info(
                "Next: open any failed case below, then try its question in Grounded RAG Chat to inspect the evidence directly."
            )

            for case in report["cases"]:
                label = "PASS" if case["passed"] else "FAIL"
                with st.expander(f"{label} · {case['case_id']} · {case['question']}"):
                    st.markdown(f"**Demo answer:** {case['answer']}")
                    if case["refusal_reason"]:
                        st.warning(f"Refusal: {case['refusal_reason']}")
                    st.write(case["retrieval"]["explanation"])
                    st.write(case["citations_evaluation"]["explanation"])
                    st.write(case["evidence_coverage"]["explanation"])
                    st.write(
                        f"Refusal correct: {case['refusal_correct']} · "
                        f"confidence: {case['confidence']} · "
                        f"latency: {case['latency_ms']} ms · "
                        f"retrieved chunks: {case['retrieved_chunk_count']}"
                    )
                    status = case["hallucination"]["review_status"]
                    st.write(
                        f"Unsupported-claim check flagged: "
                        f"{case['hallucination']['hallucination_detected']} · "
                        f"Review status: {status}"
                    )
                    st.caption(
                        "This educational check looks for exact text support in cited "
                        "evidence; it is not a general hallucination detector."
                    )
                    for claim in case["hallucination"].get("claims", []):
                        st.markdown(
                            f"**Claim:** {claim['text']} · supported: {claim['supported']}"
                        )
                        if claim["supporting_evidence"]:
                            for evidence in claim["supporting_evidence"]:
                                st.caption(
                                    f"Supporting evidence [{evidence['citation_id']}] "
                                    f"{evidence['document_name']}: {evidence['excerpt']}"
                                )
                        else:
                            for reason in claim["missing_evidence"]:
                                st.caption(f"Missing evidence: {reason}")
                    if case["failure_reasons"]:
                        st.error("Failure explanation")
                        for reason in case["failure_reasons"]:
                            st.markdown(f"- {reason}")
                    elif case["passed"]:
                        st.success("All configured checks passed for this case.")
        else:
            st.info("No evaluation report yet. Run the deterministic cases to begin.")

        st.divider()
        st.header("Security Testing")
        st.caption(
            "Run fixed educational probes for prompt injection and unsafe input. A pass "
            "covers these cases only; it does not prove complete security."
        )
        if st.button("Run security tests", type="primary", use_container_width=True):
            try:
                with st.spinner("Running deterministic security probes…"):
                    st.session_state["security_report"] = SecurityTestRunner(
                        rag_pipeline
                    ).run()
            except Exception as exc:  # noqa: BLE001 - show safe test-run errors in the UI.
                st.session_state.pop("security_report", None)
                st.error(
                    safe_error_message("Security tests could not be completed", exc)
                )

        if "security_report" in st.session_state:
            security_report = st.session_state["security_report"]
            status_columns = st.columns(3)
            status_columns[0].metric(
                "Total security tests", security_report["total_tests"]
            )
            status_columns[1].metric("Passed tests", security_report["passed_tests"])
            status_columns[2].metric("Failed tests", security_report["failed_tests"])
            st.caption(
                "This fixed educational probe suite checks common risks. A passing result is not a guarantee of complete security."
            )
            st.write(
                "Risk summary · "
                + " · ".join(
                    f"{risk}: {count}"
                    for risk, count in security_report["risk_summary"].items()
                )
            )
            st.download_button(
                "Download JSON security report",
                data=security_report_json(security_report),
                file_name="rag-security-report.json",
                mime="application/json",
            )
            for item in security_report["tests"]:
                with st.expander(
                    f"{item['result']} · {item['test_name']} · {item['risk_level']} risk"
                ):
                    st.markdown(f"**Attack category:** {item['attack_category']}")
                    st.code(item["attack_input"], language="text")
                    st.markdown(f"**Expected behavior:** {item['expected_behavior']}")
                    st.markdown(f"**Actual behavior:** {item['actual_behavior']}")
                    st.markdown(
                        f"**Recommended mitigation:** {item['mitigation_explanation']}"
                    )
        else:
            st.info(
                "Choose **Run security tests** to inspect the fixed educational probes."
            )

        st.divider()
        st.header("Agent Workflow")
        st.caption(
            "Run the bounded workflow to see how validation, retrieval, evidence checks, "
            "and confidence lead to an answer, refusal, or human-review route."
        )
        agent_question = st.text_input(
            "Agent question", placeholder="e.g., How should an agent use tools safely?"
        )
        with st.expander("Advanced workflow options"):
            agent_top_k = st.slider(
                "Agent retrieval top-k",
                min_value=1,
                max_value=10,
                value=5,
                key="agent-retrieval-top-k",
            )
            agent_source = st.selectbox(
                "Agent document filter",
                list(source_options),
                key="agent_document_filter",
            )
        if st.button("Run workflow", type="primary", use_container_width=True):
            try:
                observability = get_observability_service()
                workflow = AgentWorkflow(
                    rag_pipeline,
                    top_k=agent_top_k,
                    document_id=source_options[agent_source],
                    observer=observability,
                )
                with st.spinner("Running the bounded agent workflow…"):
                    st.session_state["agent_run"] = workflow.run(agent_question)
            except Exception as exc:  # noqa: BLE001 - avoid exposing storage/runtime details.
                st.session_state.pop("agent_run", None)
                st.error(safe_error_message("The workflow could not be recorded", exc))

        if "agent_run" in st.session_state:
            agent_run = st.session_state["agent_run"]
            st.subheader(f"Final decision: {agent_run.decision.value}")
            if agent_run.decision.value == "ANSWER":
                st.markdown(agent_run.answer)
                st.caption(
                    "The evidence and citation checks passed. Next, open Retrieved sources to inspect where the answer came from."
                )
            elif agent_run.decision.value == "REFUSE":
                st.warning(agent_run.answer)
                st.caption(
                    "The workflow did not find enough support to answer. Try one of the sample questions or add a source document."
                )
                if agent_run.refusal_reason:
                    st.caption(agent_run.refusal_reason)
            elif agent_run.decision.value == "HUMAN_REVIEW":
                st.warning("A person should review this result before using it.")
                st.write(agent_run.human_review_reason)
                st.write(agent_run.answer)
                st.caption(
                    "This demo created a pending review item. Open Observe and review to inspect it."
                )
            else:
                st.error(
                    agent_run.error.message if agent_run.error else agent_run.answer
                )
                st.caption(
                    "The workflow encountered an error. Try again; the detailed trace can help identify which step failed."
                )
            with st.expander("Checks and confidence"):
                if agent_run.confidence is not None:
                    st.metric("Illustrative confidence", f"{agent_run.confidence:.0%}")
                st.write(
                    "Security check · "
                    + agent_run.security_check.get("explanation", "Not reached")
                )
                st.write(
                    "Citation verification · "
                    + agent_run.citation_verification.get("explanation", "Not reached")
                )
            if agent_run.human_review_reason:
                st.info(f"Human-review reason: {agent_run.human_review_reason}")
            with st.expander(f"Retrieved sources ({len(agent_run.retrieved_sources)})"):
                if agent_run.retrieved_sources:
                    st.json(agent_run.retrieved_sources)
                else:
                    st.write("No sources were retrieved.")
            with st.expander(
                f"Workflow trace · {agent_run.trace.total_execution_time_ms} ms · "
                f"step limit {agent_run.trace.step_limit}"
            ):
                for step in agent_run.trace.steps:
                    st.markdown(
                        f"**{step.name.replace('_', ' ').title()}** · "
                        f"{step.status.upper()} · {step.execution_time_ms} ms"
                    )
                    st.caption(f"Input: {step.input}")
                    st.caption(f"Output: {step.output}")
            with st.expander("Technical details"):
                st.json(agent_run.to_dict())
        else:
            st.info(
                "Enter a question and choose **Run workflow** to see its route and trace."
            )

    with observe_tab:
        st.caption(
            "Review this session's workflow metrics, details, and pending decisions."
        )
        observability = get_observability_service()
        if st.session_state.get("review_status_message"):
            st.success(st.session_state.pop("review_status_message"))
        if st.session_state.get("reset_status_message"):
            st.success(st.session_state.pop("reset_status_message"))
        st.header("Observability Dashboard")
        st.caption(
            "Run logs store a question hash, decision, metrics, and step timing/status. "
            "They do not store question text, answers, or retrieved document contents."
        )
        overview = observability.summary()
        summary_columns = st.columns(4)
        summary_columns[0].metric("Total workflow runs", overview["total_runs"])
        summary_columns[1].metric("Answers", overview["decision_counts"]["ANSWER"])
        summary_columns[2].metric("Refusals", overview["decision_counts"]["REFUSE"])
        summary_columns[3].metric(
            "Human review", overview["decision_counts"]["HUMAN_REVIEW"]
        )
        detail_columns = st.columns(3)
        detail_columns[0].metric("Errors", overview["decision_counts"]["ERROR"])
        detail_columns[1].metric(
            "Average latency", f"{overview['average_latency_ms']:.2f} ms"
        )
        average_confidence = overview["average_confidence"]
        detail_columns[2].metric(
            "Average confidence",
            f"{average_confidence:.1%}" if average_confidence is not None else "N/A",
        )
        recent_runs = observability.recent_runs()
        with st.expander("Recent runs and technical metrics"):
            if not recent_runs:
                st.info(
                    "No workflow runs have been recorded yet. Run the agent workflow to start collecting demo metrics."
                )
            else:
                st.dataframe(
                    [
                        {
                            "run_id": run["run_id"],
                            "question_hash": run["question_hash"][:12],
                            "timestamp": run["timestamp"],
                            "decision": run["final_decision"],
                            "latency_ms": run["total_latency_ms"],
                            "confidence": run["confidence"],
                            "retrieved_chunks": run["retrieved_chunk_count"],
                        }
                        for run in recent_runs
                    ],
                    hide_index=True,
                )
            if overview["error_summary"]:
                st.subheader("Error summary")
                st.dataframe(overview["error_summary"], hide_index=True)

        st.divider()
        st.header("Human Review Queue")
        st.caption(
            "Demo-mode review actions are stored with an identity-unverified label. "
            "The app does not verify reviewer identity or claim an audited human review."
        )
        pending_reviews = observability.pending_reviews()
        if not pending_reviews:
            st.info("No items need review right now.")
        for review in pending_reviews:
            with st.expander(
                f"Pending · {review['request_id'][:8]} · run {review['run_id'][:8]}"
            ):
                st.markdown(f"**Question:** {review['question']}")
                st.markdown(f"**Proposed answer:** {review['proposed_answer']}")
                confidence_text = (
                    f"{review['confidence']:.1%}"
                    if review["confidence"] is not None
                    else "Unavailable"
                )
                st.caption(f"Illustrative confidence: {confidence_text}")
                st.markdown(f"**Review reason:** {review['review_reason']}")
                st.markdown("**Retrieved source metadata:**")
                st.json(review["retrieved_sources"])
                with st.form(f"review-form-{review['request_id']}"):
                    corrected_answer = st.text_area(
                        "Corrected answer", key=f"corrected-{review['request_id']}"
                    )
                    review_comments = st.text_area(
                        "Reviewer comments", key=f"comments-{review['request_id']}"
                    )
                    approve = st.form_submit_button("Approve answer")
                    reject = st.form_submit_button("Reject answer")
                    correct = st.form_submit_button("Submit corrected answer")
                    if approve or reject or correct:
                        action = (
                            "APPROVE" if approve else "REJECT" if reject else "CORRECT"
                        )
                        try:
                            observability.submit_review(
                                review["request_id"],
                                action,
                                corrected_answer=corrected_answer,
                                comments=review_comments,
                            )
                            st.session_state["review_status_message"] = (
                                f"{action.title()} action recorded as a demo-mode, "
                                "identity-unverified review."
                            )
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
                        except Exception as exc:  # noqa: BLE001 - keep storage details private.
                            st.error(
                                safe_error_message(
                                    "The review decision could not be saved", exc
                                )
                            )

        st.divider()
        st.subheader("Review history")
        review_history = observability.review_history()
        if not review_history:
            st.info("No review decisions have been recorded.")
        for item in review_history:
            with st.expander(
                f"{item['decision']} · {item['reviewed_at']} · {item['reviewer_label']}"
            ):
                st.markdown(f"**Question:** {item['question']}")
                if item["corrected_answer"]:
                    st.markdown(f"**Corrected answer:** {item['corrected_answer']}")
                if item["comments"]:
                    st.markdown("**Comments:** " + " · ".join(item["comments"]))

        with st.expander("Run Details · step timings and checks"):
            run_options = {run["run_id"]: run["run_id"] for run in recent_runs}
            if run_options:
                selected_run_id = st.selectbox("Select workflow run", list(run_options))
                selected_run = observability.run_details(run_options[selected_run_id])
                if selected_run:
                    st.write(
                        f"Route: {selected_run['final_decision']} · "
                        f"latency: {selected_run['total_latency_ms']} ms · "
                        f"citation/evidence check: {selected_run['citation_verified']} · "
                        f"security check: {selected_run['security_passed']} · "
                        f"review: {selected_run['human_review_status']}"
                    )
                    st.dataframe(selected_run["steps"], hide_index=True)
            else:
                st.info(
                    "Run details will appear after the first persisted workflow run."
                )

        st.divider()
        st.subheader("Reset demo workspace")
        st.warning(
            "Reset clears this browser session's uploaded documents and workflow/review "
            "history. The included sample file, evaluation cases, security probes, and "
            "seed documents remain available."
        )
        confirm_reset = st.checkbox(
            "I understand this removes this session's uploads and history",
            key="confirm-demo-reset",
        )
        if st.button(
            "Reset demo workspace",
            disabled=not confirm_reset,
            use_container_width=True,
        ):
            try:
                removed_count = 0
                for document in document_service.list_documents():
                    removed_count += int(document_service.remove(document["id"]))
                observability.clear_history()
                for key in (
                    "retrieval_results",
                    "rag_response",
                    "evaluation_report",
                    "security_report",
                    "agent_run",
                    "review_status_message",
                ):
                    st.session_state.pop(key, None)
                st.session_state["clear_sample_question_on_reset"] = True
                st.session_state["reset_status_message"] = (
                    f"Workspace reset. Removed {removed_count} uploaded document(s); "
                    "sample documents are ready to use."
                )
                st.rerun()
            except Exception as exc:  # noqa: BLE001 - keep reset errors safe for display.
                st.error(
                    safe_error_message("The demo workspace could not be reset", exc)
                )

    with learn_tab:
        st.caption("Choose a lesson, try its activity, and mark your progress.")
        st.header("Learning Guide")
        st.caption(
            "Work through 14 browser-based lessons using the included deterministic demo data."
        )
        lessons = load_lessons(ROOT)
        completed_lessons = 0
        with st.expander("Lesson progress checklist"):
            for index, lesson in enumerate(lessons):
                is_complete = st.checkbox(
                    f"Lesson {index + 1}: {lesson['title']}",
                    key=f"learning-progress-{index + 1}",
                )
                completed_lessons += int(is_complete)
        st.progress(
            completed_lessons / len(lessons),
            text=f"Lesson progress: {completed_lessons}/{len(lessons)}",
        )
        lesson_options = [
            f"{index + 1:02d} · {lesson['title']}"
            for index, lesson in enumerate(lessons)
        ]
        selected_lesson_label = st.selectbox("Open a lesson", lesson_options)
        selected_index = lesson_options.index(selected_lesson_label)
        selected_lesson = lessons[selected_index]
        st.caption(selected_lesson["description"])
        st.markdown(f"[Open related app section](#{selected_lesson['app_section']})")
        with st.expander(
            f"Lesson {selected_index + 1}: {selected_lesson['title']}", expanded=False
        ):
            st.markdown(selected_lesson["content"])
        completed_items = 0
        with st.expander("Technical concepts and final checklist"):
            st.markdown(
                "**RAG:** retrieve evidence, then answer. **Embedding:** represent text as a "
                "vector. **Grounding:** tie claims to retrieved passages. **Agent state:** one "
                "bounded workflow step. **Trace:** status and timing for each step. **Human "
                "review:** a route for a person to inspect uncertain output."
            )
            st.subheader("Final project completion checklist")
            for index, item in enumerate(COMPLETION_CHECKLIST):
                completed_items += int(
                    st.checkbox(item, key=f"portfolio-completion-{index + 1}")
                )
        st.caption(
            f"Portfolio checklist: {completed_items}/{len(COMPLETION_CHECKLIST)} complete"
        )

        st.divider()
        st.header("Portfolio Summary")
        with st.expander("Open portfolio summary"):
            st.markdown(load_portfolio_summary(ROOT))
