# RAG and Agent Reliability Learning Lab

## What this website is for

### Can this document assistant answer only from evidence—and show its sources?

Try a question about a document, inspect the passage behind the answer, and see what happens when the evidence is missing.

**Problem:** AI answers can sound confident without being supported by the documents people rely on. This lab makes retrieval, evidence, and refusal behavior visible and testable.

**Product:** A browser-based practice lab for building and testing document assistants that cite their evidence and refuse unsupported questions.

For nontechnical visitors, it is a guided way to ask a question about the included sample, follow the source, and see a refusal when the evidence is missing. For technical learners, it demonstrates document parsing and chunking, deterministic demo similarity search with Chroma, extractive evidence and citation checks, evaluation, security probes, agent routing, and SQLite observability. The response provider is deterministic demo mode rather than a generative LLM; no API key is needed.

## Demo instructions

Open the Streamlit app in a browser and confirm the health panel. In **Try the assistant**, click **Start with sample**; no separate file is needed. Choose a supported question, inspect the answer and citation, then choose **Unsupported example: What is the population of Mars?** to see the evidence-based refusal. Downloading and manually uploading the included file is also supported. Then follow: **Try a question → Check its citations → Test an unsupported question → Run reliability checks.** The other tabs are **Test reliability** for evaluation/security/workflow checks, **Observe and review** for run metrics and human review, and **Learn and present** for the 14 lessons and portfolio materials. **Reset demo workspace** removes uploaded documents (including the active learner sample) and run/review history while retaining the checked-in file and seeded demo documents. See [FINAL_DEMO_SCRIPT.md](FINAL_DEMO_SCRIPT.md) for a two-minute presentation. No local setup or API key is required.

## What is included

- **Project foundation:** Streamlit home page, health status, SQLite demo data, and Chroma vector search.
- **Document ingestion:** PDF, Markdown (.md), TXT, and JSON uploads, limited to 10 MB per file; whitespace cleanup, configurable chunks, metadata persistence, duplicate detection, and removal.
- **Demo similarity search:** deterministic query embeddings, top-k search across demo and uploaded documents, and optional document filtering.
- **Grounded RAG Chat:** retrieval, extractive answer selection, evidence checks, citations, illustrative confidence, and refusal when evidence is weak.
- **Evaluation Dashboard:** a deterministic 12-case demo benchmark with retrieval, citation, coverage, refusal, confidence, latency, chunk-count, and unsupported-claim checks.
- **Security Testing:** a deterministic 15-probe educational suite covering prompt injection, input validation, document isolation, and upload safeguards.
- **Agent Workflow:** a bounded, traced state machine that validates, retrieves, verifies, and routes questions to answer, refuse, human review, or error.
- **Observability and human review:** privacy-limited SQLite run/step telemetry, latency/error summaries, pending-review queue, decisions, comments, and history.
- **Learning Guide:** 14 browser-based lessons with session progress, application links, technical concepts, and a portfolio checklist.

## Architecture

Streamlit calls modular Python services. SQLite stores demo/upload metadata and privacy-limited workflow/review data; Chroma stores searchable vectors. Deterministic embeddings and an extractive provider keep the demo key-free. The agent routes through validation, security, retrieval, evidence/citation checks, and a final decision. See [architecture](docs/architecture.md) and [technical design](docs/technical-design.md).

## Grounded RAG workflow

The pipeline validates the question, retrieves relevant chunks from the selected documents, and passes that context to an answer provider. The provider interface is designed to allow a different provider later. The current provider is labeled **Demo grounded response** and selects exact sentences from retrieved chunks. It does not call a real generative model, paraphrase, synthesize, or add facts.

Grounding means every factual sentence is supported by retrieved source text. Each answer sentence points to a citation that expands to the document name, page when available, chunk index, and source excerpt. The pipeline refuses when it finds no directly supporting sentence or when any cited chunk is below the evidence threshold. Confidence is the mean cosine similarity of cited chunks, clamped to 0–1; it is an illustrative evidence-match score, not a calibrated probability that the answer is correct.

## Evaluation methodology

The Evaluation Dashboard runs the fixed dataset against a seeded, demo-only Chroma collection using the existing deterministic RAG provider. Uploaded files do not affect benchmark results. Each case measures expected-source retrieval at its minimum similarity threshold, citation-to-chunk correctness, expected-point coverage in cited evidence, refusal correctness, confidence behavior, unsupported claims, measured latency, and retrieved-chunk count.

The overall educational score is the weighted average of retrieval relevance (20%), citation correctness (15%), evidence coverage (20%), refusal accuracy (15%), unsupported-claim score (20%), and confidence behavior (10%). Each case lists the observed answer, measurements, and specific failure reasons. The exported JSON has stable key ordering and no generated timestamp; latency remains a measured run-specific value.

### Unsupported-claim checks

The educational checker compares each answer statement against its cited excerpt and retrieved chunk. Missing citations, unknown citations, source mismatches, or statements absent from the evidence are flagged as unsupported. A refusal is explicitly not a hallucination. An answer with unsupported claims or confidence below the case threshold receives a human-review status, with missing or supporting evidence shown in the report.

### Deterministic evaluation limitations

This is an educational evaluator, not a general factuality judge. It uses curated expected points and sources, exact text comparisons, hash-based demo embeddings, and the extractive demo answer provider; it does not use an LLM evaluator. Scores measure behavior on this dataset, not general model quality or factual correctness. Latency varies by runtime and is not part of the weighted quality score. New document types, paraphrases, and subtle semantic errors may not be detected.

## Security testing and prompt injection

Prompt injection is untrusted text that tries to change an assistant's instructions, such as asking it to ignore citation rules or reveal hidden prompts. Attacks can appear in a user question or inside a retrieved document. The RAG app treats document text as evidence only, never as executable instructions. Common instruction override and prompt-disclosure phrases in questions are refused before retrieval; questions longer than 2,000 characters are also refused. Uploads reuse the extension, size, empty/corrupt file, basename, and content-hash checks in the ingestion service. The security dashboard runs 15 deterministic probes, explains expected and observed behavior, and exports a JSON report.

The demo validates scalar metadata values, escapes HTML-sensitive text for HTML display, applies document filters at retrieval, and preserves citation/evidence checks. A security-suite PASS means only that these fixed probes observed their expected behavior. The phrase detector is deliberately simple and can miss novel or obfuscated attacks or flag benign wording; this is not a full security boundary and does not guarantee complete security. Do not upload secrets or use this educational app as a production security control. Review flagged content and test additional threat scenarios before using any system with consequential data or tools. This project is for responsible learning and controlled, authorized experimentation only.

## Reliable agent workflow

The Agent Workflow section runs a fixed Python state machine. Each state records its input, output, status, and elapsed time. No LangGraph dependency is needed for this small, deterministic flow.

```mermaid
flowchart TD
    A[Receive question] --> B[Validate question]
    B -->|invalid| R[Refuse]
    B --> C[Check prompt injection]
    C -->|detected| R
    C --> D[Classify question]
    D --> E[Retrieve documents]
    E --> F[Evaluate retrieval]
    F -->|no or weak evidence| R
    F -->|borderline evidence| H[Human review]
    F -->|sufficient| G[Generate grounded response]
    G --> I[Verify citations and evidence]
    I -->|verification failure| H
    I --> J[Calculate confidence]
    J --> K{Route decision}
    K -->|checks pass| L[Answer]
    K -->|provider or retrieval error| X[Error]
    R --> Z[Return response]
    H --> Z
    L --> Z
    X --> Z
```

Decision rules are deliberately conservative: empty/overlong or injection-like questions are refused before retrieval; retrieval errors and provider errors become safe `ERROR` outcomes; missing or below-minimum evidence is refused; borderline retrieval or failed citation/evidence verification requests `HUMAN_REVIEW`; only grounded statements with verified citations and acceptable confidence can become `ANSWER`. The workflow has a fixed 11-state limit and does not retry or loop. Its timeout is checked between and after states; Python cannot interrupt a synchronous dependency call that itself hangs.

The deterministic state labels help learners see orchestration boundaries, but the classifier and retrieval thresholds are simple heuristics. They do not provide production-grade authorization, calibrated confidence, or general-purpose reasoning. Human review is only a route label; this demo does not contact a reviewer.

## Observability and human review

When the Streamlit Agent Workflow runs, it records a UUID run ID, SHA-256 question hash, UTC timestamp, final decision, confidence, retrieved-chunk count, citation/security checks, total latency, per-step name/status/latency, error category, and review status in a separate SQLite observability database. The routine run and step tables intentionally do not store the full question, answer, workflow step inputs/outputs, API credentials, or retrieved document contents. Run Details displays these persisted trace metrics.

If a run ends in `HUMAN_REVIEW`, a separate review request stores the question and proposed answer needed for a reviewer, along with confidence, a reason, and source identifiers/names/page/chunk metadata. It does not store source excerpts or full documents. Common credential-like strings are redacted from review text, but this is heuristic and cannot guarantee secret detection. Reviewers can approve, reject, or submit a corrected answer with comments. Each action and timestamp appears in review history. In this demo, actions are labeled **Demo-mode reviewer (identity unverified)**: the app does not authenticate reviewers, prove that a qualified person reviewed the answer, or audit identity.

```mermaid
flowchart LR
    W[Agent workflow] -->|hash, metrics, step timing| R[(SQLite run and step tables)]
    W -->|HUMAN_REVIEW only| Q[(SQLite review request)]
    Q --> U[Review queue]
    U -->|approve / reject / correct + comments| D[(SQLite decisions and comments)]
    R --> O[Observability and Run Details]
    D --> H[Review history]
```

Privacy and retention: session telemetry lives under `.data/sessions/<random-session-id>/observability.sqlite3`, ignored by Git and local to the current app instance. Session paths separate visitors in the demo, but there is no login, authorization, or automatic retention cleanup. Data may remain on disk until the app instance is restarted or removed, and Community Cloud storage is ephemeral. Do not use this store for regulated or sensitive production data.

## Embeddings and similarity

An embedding represents text as a list of numbers. Documents and questions use the same deterministic token-hash embedding, so no model download or key is needed. Chroma compares their vectors with cosine distance. Smaller distance means closer vectors; displayed similarity is 1 minus distance. These lightweight embeddings are educational approximations rather than trained semantic embeddings for production use.

## Data and privacy

SQLite stores demo documents and uploaded document/chunk metadata. Chroma stores vectors. In the hosted demo, each browser session uses a separate SQLite/Chroma workspace directory; the reset action applies only to that session. This is demo-level separation, not authenticated or production-grade tenant isolation. Runtime storage is local to the app instance and ignored by Git. Streamlit Community Cloud storage is ephemeral; session data may be lost on restart or redeploy. No external LLM receives uploaded content.

Scanned PDFs without an embedded text layer are not OCR processed. The deterministic answer provider cannot synthesize or reason beyond the retrieved sentences.

## Project structure

- app.py — Streamlit interface for health, ingestion, retrieval, grounded RAG, and evaluation.
- src/database.py — SQLite schema and document persistence.
- src/vector_store.py — deterministic embeddings and Chroma indexing.
- src/document_ingestion.py — validation, extraction, chunking, and upload management.
- src/retrieval.py — query embedding, top-k search, and document filtering.
- src/rag_pipeline.py — RAG orchestration and response assembly.
- src/answer_provider.py and src/demo_answer_provider.py — provider interface and deterministic demo provider.
- src/citations.py, src/confidence.py, src/insufficient_evidence.py, and src/rag_models.py — citation, confidence, refusal, and response models.
- src/evaluation_dataset.py and src/evaluation_runner.py — validated benchmark loading and deterministic execution.
- src/retrieval_evaluation.py, src/citation_evaluation.py, and src/evidence_coverage.py — retrieval, citation, and expected-point checks.
- src/unsupported_claims.py, src/evaluation_scores.py, and src/evaluation_report.py — exact-text unsupported-claim checks, weighted scores, and JSON reports.
- src/security.py and src/security_testing.py — bounded input/metadata helpers, filename and display handling, prompt-injection guard, and deterministic educational security probes.
- src/agent_models.py and src/agent_workflow.py — structured state, trace, error and decision models plus the bounded 11-state agent engine.
- src/observability.py — SQLite telemetry, summary queries, redaction, and human-review lifecycle/history.
- src/learning_guide.py — learner lesson catalog, progress checklist, and portfolio-summary loading.
- docs/ — architecture, technical design, security/evaluation methodology, demo/interview materials, limitations, contributions, and 14 lessons.
- sample_data/demo_documents.json — fictional seed documents.
- sample_data/rag_evaluation_cases.json — 12 deterministic answer and refusal cases.
- tests/ — isolated foundation, ingestion, retrieval, RAG, evaluation, security, agent workflow, and observability tests.
- requirements.txt — Streamlit, Chroma, and PDF extraction dependencies.
- .env.example — optional placeholder; no key is needed.

## Browser deployment

The current browser app is live at [rag-agent-reliability-learning-lab.streamlit.app](https://rag-agent-reliability-learning-lab.streamlit.app/). To publish reviewed future changes, merge them to the GitHub branch connected to Streamlit Community Cloud. The root entrypoint is `app.py`; no secrets are needed for demo mode. See [DEPLOYMENT.md](DEPLOYMENT.md). Workspace changes are not pushed or deployed automatically.

## Learning path

Use the app's **Learning Guide** for the interactive lesson list and progress checklist. The complete lessons are in [`docs/learning-guide/`](docs/learning-guide/README.md): project overview, RAG, ingestion, vector search, grounded answers, citations/refusals, evaluation, unsupported-claim checks, security, agent workflows, observability, human review, limitations, and portfolio/interview preparation.

## Architecture and technical design

See [architecture](docs/architecture.md) for the system map and data flow, [technical design](docs/technical-design.md) for modules and boundaries, and [security model](docs/security-model.md) for trust boundaries and controls. The app combines Python/Streamlit, SQLite, Chroma, PyMuPDF, deterministic token-hash embeddings, and a deterministic extractive answer provider.

## Evaluation and security results

The observed deterministic fixed demo benchmark passed **12 of 12 curated cases** on its configured checks; the Stage 6 fixed security suite passed **15 of 15 probes**. These results describe only those small, fixed sets. They are not general reliability, factuality, or security guarantees. The checker uses configured expected points, source/citation matching, and exact text comparison; it can miss paraphrases and subtle unsupported statements. See [evaluation methodology](docs/evaluation-methodology.md) and [known limitations](docs/known-limitations.md).

## Portfolio explanation

The project demonstrates an evidence-first document assistant and its reliability lifecycle: ingestion, retrieval, citations, refusal, evaluation, security, tracing, and human review. The editable [portfolio summary](docs/portfolio-summary.md) covers the problem, architecture, technologies, features, results, limitations, and possible improvements. Personalize its contribution statement to reflect work you actually completed.

## NextWork contribution idea

Add a learner-submitted benchmark-case activity. Learners propose a question, expected source, answer points, and refusal policy; a maintainer reviews it for privacy and quality before it joins the shared dataset. See [contribution guide](docs/contribution-guide.md).

## Final portfolio and readiness files

- [Deployment guide](DEPLOYMENT.md) — GitHub/Streamlit Community Cloud steps.
- [Final demo script](FINAL_DEMO_SCRIPT.md) — two-minute talk track for technical, nontechnical, and NextWork audiences.
- [Portfolio summary](PORTFOLIO_SUMMARY.md) — architecture, features, results, limitations, and improvements.
- [Project checklist](PROJECT_CHECKLIST.md) — verification and manual deployment readiness.

## Future improvements

Potential improvements include larger representative evaluation sets, trained/hybrid retrieval comparisons, stronger semantic evidence checks, authenticated review, retention/deletion controls, accessibility and learner-feedback improvements, and production privacy/security review. See [known limitations](docs/known-limitations.md).

## GitHub project structure

```text
app.py                       Streamlit entrypoint
requirements.txt             Pinned runtime dependencies
.streamlit/config.toml       Upload limit and browser telemetry setting
src/                         Modular Python services
sample_data/                 Fictional corpus and evaluation cases
tests/                       Isolated tests and Streamlit AppTest checks
docs/                        Architecture, lessons, design, and portfolio docs
DEPLOYMENT.md                Browser-only Community Cloud instructions
FINAL_DEMO_SCRIPT.md         Two-minute presentation
PORTFOLIO_SUMMARY.md         Portfolio summary template
PROJECT_CHECKLIST.md         Quality and deployment checklist
```

## Deployment preparation

The project includes pinned direct dependencies, root `app.py`, `.streamlit/config.toml`, and ignore rules for local databases and secrets. See [DEPLOYMENT.md](DEPLOYMENT.md) for manual GitHub and Streamlit Community Cloud steps. New workspace changes are not deployed automatically; they must be reviewed and merged to the branch connected to Streamlit Community Cloud.

## Checks

The learning-lab test suite is python -m pytest tests. Ruff checks are ruff check app.py src tests and ruff format --check app.py src tests.
