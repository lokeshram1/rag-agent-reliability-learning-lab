# RAG and Agent Reliability Learning Lab — Portfolio Summary

## Project description

A standalone educational application that demonstrates how to ingest documents, retrieve evidence, provide cited extractive responses, measure reliability, test common security cases, route agent decisions, and review uncertain results.

## Problem solved

Document assistants can return fluent but unsupported or unsafe answers. This lab makes evidence, citations, refusal decisions, security checks, evaluation, workflow traces, and review actions visible to learners.

## Architecture and technologies

Python and Streamlit form the application. SQLite stores demo and upload metadata plus privacy-limited observability/review data. Chroma provides vector search with deterministic token-hash embeddings. PyMuPDF extracts text from text-based PDFs. The answer provider selects exact sentences; no external LLM or API key is used.

## Reliability and security features

- File type/size/empty/corrupt/duplicate validation, filename sanitization, and metadata bounds.
- Top-k vector retrieval with document filtering and traceable source metadata.
- Extractive grounded answers, citations, evidence checks, illustrative confidence, and refusal.
- Curated RAG evaluation, claim-level unsupported-content checks, and security probes.
- Bounded 11-state agent workflow with ANSWER, REFUSE, HUMAN_REVIEW, and ERROR routes.
- SQLite run/step metrics, privacy-limited logs, and an identity-unverified demo review queue.
- Fourteen browser-based lessons and project/interview documentation.

## Recorded educational results

The Stage 5 run passed 12/12 curated evaluation cases with 100% on the configured educational measures. The Stage 6 run passed 15/15 fixed security probes. These sample results do not establish general factual accuracy or complete security.

## Limitations and next steps

Search uses token-hash vectors, answers are extractive, evaluation/security sets are small, text matching and injection detection are heuristic, confidence is not calibrated, PDF OCR is absent, and the hosted local database may be ephemeral. A production path could add representative benchmarks, trained/hybrid retrieval, authenticated access and review, retention/deletion controls, and monitoring while preserving privacy.

## Personal contribution

Before sharing, replace this paragraph with the work you personally completed, the tests or demonstrations you performed, and the learning outcomes you can explain. Do not claim work you did not do.
