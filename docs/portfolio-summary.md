# Portfolio summary

> Personalize the “My contribution” sentence before publishing. Only claim work you completed and can explain.

## Problem solved

The project teaches how a document-based assistant can retrieve evidence, answer with citations, refuse unsupported questions, and expose reliability/security decisions.

## System architecture

Streamlit presents the learning interface. Python modules handle ingestion, retrieval, grounded RAG, evaluation, security testing, the bounded agent workflow, SQLite observability/review, and Chroma search.

## Technologies used

Python, Streamlit, SQLite, Chroma, PyMuPDF, pytest, Ruff, deterministic token-hash embeddings, and Markdown/Mermaid documentation.

## Reliability features

Evidence-linked extractive responses, citation checks, evidence-based refusals, illustrative confidence, evaluation metrics, unsupported-claim detection, bounded workflow routes, safe error categories, run tracing, and human-review queue.

## Security features

File type/size/empty/duplicate checks, filename sanitization, bounded metadata, question length checks, common prompt-injection detection, document filtering, evidence-only response construction, safe text rendering, and fixed security probes.

## Evaluation results

At the Stage 5 implementation check, the deterministic 12-case benchmark passed 12/12 configured examples. At Stage 6, 15/15 fixed educational security probes passed. These are observations on small curated tests, not general quality or security guarantees.

## Limitations

Token-hash retrieval, extractive answers, exact-match checks, small test sets, heuristic injection/redaction, illustrative confidence, no OCR, local/ephemeral storage, and unverified demo review.

## Possible future improvements

Improve lesson accessibility and learner feedback; expand versioned adversarial/domain evaluation; benchmark trained embeddings against the deterministic baseline; add authenticated review and retention controls; evaluate hybrid retrieval; and define a privacy-preserving contribution process.

## My contribution

Replace this sentence with the features you personally implemented, the evidence you collected, and what you learned.
