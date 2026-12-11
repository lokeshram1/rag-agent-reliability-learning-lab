# Two-minute demo script

## Shared two-minute flow

**0:00–0:20 — Problem.** “This project explores how to answer questions from documents while making evidence, reliability checks, and failure routes visible.”

**0:20–0:45 — Ingestion and retrieval.** Upload a small safe TXT/Markdown sample or use the seeded documents. Search a question and show the matching chunk, similarity, and source metadata.

**0:45–1:05 — Grounded answer.** Ask a question present in the demo corpus. Expand citations and compare the extractive sentence with its source. Mention that the provider is deterministic and is not an LLM.

**1:05–1:25 — Reliability.** Run Evaluation Dashboard or Security Testing. Show a case explanation or prompt-injection refusal. Clarify that scores and probes are educational.

**1:25–1:45 — Workflow and review.** Run a supported or borderline question. Show the state trace and final decision. If a review request exists, show how it can be approved/rejected/corrected and that demo reviewer identity is unverified.

**1:45–2:00 — Close.** “The prototype favors evidence and inspectability. Production work would need trained embeddings, broader evaluation, robust authorization, retention, and authenticated review.”

## Audience framing

- **Technical hiring manager:** emphasize modular services, SQLite/Chroma boundaries, deterministic tests, trace fields, refusal rules, and concrete production gaps.
- **Nontechnical hiring manager:** emphasize finding answers in documents, showing sources, refusing unsupported questions, and sending uncertain cases for review.
- **NextWork team member:** emphasize the learning path, small browser-based exercises, portfolio artifacts, and possible collaboration to add learner feedback or new evaluation cases.

## Presenter note

Only claim actions you performed yourself. Avoid uploading confidential documents in a demo.
