# RAG and Agent Reliability Learning Lab

A standalone Streamlit and Python educational project for building, evaluating, securing, observing, and improving RAG and AI agent systems. The demo runs without API keys, paid APIs, Docker, external cloud services, PostgreSQL, or Ollama.

## What is included

- **Project foundation:** Streamlit home page, health status, SQLite demo data, and Chroma vector search.
- **Document ingestion:** PDF, Markdown (`.md`), TXT, and JSON uploads, limited to 10 MB per file; whitespace cleanup, configurable chunks, metadata persistence, duplicate detection, and removal.
- **Retrieval explorer:** deterministic query embeddings, top-k search across demo and uploaded documents, and optional document filtering.
- **Grounded RAG Chat:** retrieval, extractive answer selection, evidence checks, citations, illustrative confidence, and refusal when evidence is weak.

## Grounded RAG workflow

The pipeline validates the question, retrieves relevant chunks from the selected documents, and passes that context to an answer provider. The provider interface is designed to allow a different provider later. The current provider is labeled **Demo grounded response** and selects exact sentences from retrieved chunks. It does not call a real generative model, paraphrase, synthesize, or add facts.

Grounding means every factual sentence is supported by retrieved source text. Each answer sentence points to a citation that expands to the document name, page when available, chunk index, and source excerpt. The pipeline refuses when it finds no directly supporting sentence or when any cited chunk is below the evidence threshold. Confidence is the mean cosine similarity of cited chunks, clamped to 0–1; it is an illustrative evidence-match score, not a calibrated probability that the answer is correct.

## Embeddings and similarity

An embedding represents text as a list of numbers. Documents and questions use the same deterministic token-hash embedding, so no model download or key is needed. Chroma compares their vectors with cosine distance. Smaller distance means closer vectors; displayed similarity is `1 - distance`. These lightweight embeddings are educational approximations rather than trained semantic embeddings for production use.

## Data and privacy

SQLite stores demo documents and uploaded document/chunk metadata. Chroma stores searchable vectors. Runtime data is local to the app instance and ignored by Git (`.data/`, `.chroma/`). Streamlit Community Cloud storage is ephemeral, so data is recreated when the app starts. No external LLM receives uploaded content.

Scanned PDFs without an embedded text layer are not OCR processed. The deterministic answer provider cannot synthesize or reason beyond the retrieved sentences.

## Project structure

- `app.py` — Streamlit interface for health, ingestion, retrieval, and grounded RAG.
- `src/database.py` — SQLite schema and document persistence.
- `src/vector_store.py` — deterministic embeddings and Chroma indexing.
- `src/document_ingestion.py` — validation, extraction, chunking, and upload management.
- `src/retrieval.py` — query embedding, top-k search, and document filtering.
- `src/rag_pipeline.py` — RAG orchestration and response assembly.
- `src/answer_provider.py`, `src/demo_answer_provider.py` — provider interface and deterministic demo provider.
- `src/citations.py`, `src/confidence.py`, `src/insufficient_evidence.py`, `src/rag_models.py` — citation, confidence, refusal, and response models.
- `sample_data/demo_documents.json` — fictional seed documents.
- `tests/` — isolated foundation, ingestion, retrieval, and RAG tests.
- `requirements.txt` — Streamlit, Chroma, and PDF extraction dependencies.
- `.env.example` — optional placeholder; no key is needed.

## Browser deployment

For browser access through Streamlit Community Cloud, connect this folder as its own GitHub repository and set the app file path to `app.py`. No secrets are required. This project has not been deployed.

## Checks

The learning-lab test suite is `python -m pytest tests`. Ruff checks are `ruff check app.py src tests` and `ruff format --check app.py src tests`.
