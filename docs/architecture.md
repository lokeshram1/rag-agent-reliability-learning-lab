# Architecture

## Overview

The standalone app is a Python/Streamlit educational lab. The runtime is deterministic and uses local SQLite and Chroma; there is no external model call.

```mermaid
flowchart TD
    UI[Streamlit learning interface] --> ING[Document ingestion]
    ING --> SQLITE[(SQLite documents and chunks)]
    ING --> VEC[(Chroma vector collection)]
    Q[Question] --> SEC[Question validation and security check]
    SEC --> RET[Retrieval service]
    VEC --> RET
    RET --> RAG[Grounded extractive RAG]
    RAG --> CITE[Citation and evidence checks]
    CITE --> DEC{Agent workflow decision}
    DEC -->|ANSWER / REFUSE / ERROR| OUT[Final response]
    DEC -->|HUMAN_REVIEW| REVIEW[Review queue]
    DEC --> OBS[(SQLite observability)]
    REVIEW --> OBS
    EVAL[Evaluation suite] --> RET
    TEST[Security probes] --> SEC
```

## Components

- `app.py`: Streamlit UI for ingestion, retrieval, RAG, evaluation, security, workflow, learning guide, observability, and review.
- `src/document_ingestion.py`: validates and extracts files, chunks text, and coordinates persistence/indexing.
- `src/database.py`: demo content and uploaded-document metadata/chunks in SQLite.
- `src/vector_store.py`: deterministic token-hash embeddings and Chroma indexing.
- `src/retrieval.py`: top-k search and optional document filter.
- `src/rag_pipeline.py`: demo provider, grounding, citations, confidence, and evidence refusal.
- `src/evaluation_*`, `src/*_evaluation.py`, and `src/unsupported_claims.py`: deterministic fixed-data evaluation.
- `src/security.py` and `src/security_testing.py`: input safeguards and fixed educational probes.
- `src/agent_workflow.py`: bounded 11-state orchestration and final routing.
- `src/observability.py`: privacy-limited telemetry and demo review queue/history.

## Data flow

Upload text is extracted and chunked, metadata is written to SQLite, and vectors are placed in Chroma. A question passes validation and security checks before retrieval. The provider selects verbatim supported sentences. Citation/evidence verification and confidence affect the route. Run metrics and step timings are stored separately; only review-routed requests store redacted question/answer text and source metadata needed for review.
