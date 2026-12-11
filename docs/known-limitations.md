# Known limitations

## Model and retrieval

- The demo uses deterministic token-hash vectors rather than trained semantic embeddings.
- The response provider extracts exact sentences; it does not synthesize, reason, or paraphrase.
- Similarity thresholds are illustrative, not calibrated.
- Scanned PDFs are not OCR processed.

## Evaluation and security

- Evaluation uses 12 curated examples, and security testing uses 15 fixed probes.
- Exact string matching can miss paraphrases and subtle claims or flag harmless wording.
- Prompt injection and credential redaction are heuristic.
- Passing tests is not proof of factual correctness or complete security.

## Workflow and review

- Question classification and routing thresholds are simple rules.
- The timeout is checked between/after synchronous states; it cannot interrupt a blocked dependency call.
- Human review only records a demo action. Reviewer identity is unverified; there is no approval authority model.

## Operations and privacy

- SQLite and Chroma are local to the app instance; hosted storage may be ephemeral.
- There is no built-in deletion/retention UI, encryption-at-rest policy, user login, monitoring alerting, or multi-tenant access control.
- Routine telemetry stores hashes and metrics. Review records retain redacted questions/answers needed for review; redaction may miss sensitive values.

Use fictional or non-sensitive learning documents. Do not describe this project as production-ready or secure by default.
