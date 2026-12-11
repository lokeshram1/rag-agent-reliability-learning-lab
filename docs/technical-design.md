# Technical design

## Runtime

- Python application served by Streamlit Community Cloud when a user chooses to deploy.
- SQLite for demo documents, uploaded metadata/chunks, workflow metrics, and review records.
- Chroma for vector indexing/search.
- PyMuPDF for text extraction from text-based PDFs.
- Deterministic signed token-hash embeddings; no API key or external LLM.

## Ingestion and retrieval

Accepted types are PDF, Markdown, TXT, and JSON, with a 10 MiB byte limit. Text is normalized and split into overlapping character chunks. SHA-256 of file bytes prevents duplicate ingestion. Metadata contains document/source identifiers, type, chunk index, upload time, and page where available. Retrieval embeds the query with the same deterministic function and uses cosine distance in Chroma.

## RAG and orchestration

The provider interface returns extractive statements. Citation construction keeps only statements that appear verbatim in their declared retrieved chunk. The RAG pipeline refuses when evidence/citation checks fail. `AgentWorkflow` executes a fixed 11-step sequence with an 11-step cap, threshold-based refusal/review routes, and safe error categories.

## Evaluation and security

The fixed 12-case evaluation dataset is demo-only; citation and unsupported-claim checks use exact text matching. The 15 security probes are deterministic examples, not a security certification. See [evaluation methodology](evaluation-methodology.md) and [security model](security-model.md).

## Observability and review

`ObservabilityService` stores hashes and metrics in its own SQLite file. Workflow steps persist names, statuses, runtimes, and error categories, not step input/output. `HUMAN_REVIEW` creates a separate request containing redacted question/answer, reason, confidence, and source metadata without chunk excerpts. Review actions are unverified demo records.

## Design tradeoffs

The approach favors inspectability, deterministic behavior, and a small dependency set over semantic power, answer fluency, scale, or production security. Cloud-hosted filesystem storage is ephemeral unless a deployment supplies a persistence strategy; this project does not configure one.
