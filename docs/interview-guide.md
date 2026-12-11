# Interview guide

## Why did you build this project?

I wanted a hands-on way to learn the full reliability path around document question answering: ingestion, retrieval, grounding, evaluation, security, workflow decisions, observability, and review. The deterministic demo makes those steps inspectable without paid services or API keys.

## How does the RAG pipeline work?

It embeds a question, retrieves relevant chunks from Chroma, selects verbatim supported sentences through a provider interface, constructs citations from retrieved records, calculates illustrative confidence, and refuses if evidence is insufficient. The current provider is extractive demo mode, not an LLM.

## How do you reduce hallucinations?

The answer provider only selects sentences from retrieved evidence; citation creation verifies record IDs and exact text; an unsupported-claim checker compares answer claims with cited chunks; weak evidence causes refusal or human-review routing. These checks reduce specific failure modes but do not guarantee factual correctness.

## How do you test prompt injection?

The security suite runs fixed probes for instruction override, system-prompt disclosure, citation/evidence bypass, malicious document instructions, metadata, uploads, and document filtering. User-question patterns are refused before retrieval. This is a small deterministic educational suite, not complete attack coverage.

## Why is human review needed?

Some evidence is borderline or citation checks fail. A review route lets a person assess an answer before use. The demo queue supports approve/reject/correct and comments but does not authenticate reviewers.

## How does the agent workflow make decisions?

An 11-state loop-free workflow validates input, checks security, classifies, retrieves, evaluates evidence, generates a grounded response, verifies citations, calculates confidence, and routes to ANSWER, REFUSE, HUMAN_REVIEW, or ERROR. Weak evidence and failures cannot silently become an answer.

## What would you change for production?

Use access-controlled document stores, trained embeddings and hybrid retrieval, stronger ingestion isolation, identity-aware authorization and review, redacted/encrypted observability with retention policies, robust secret detection, larger adversarial and domain-specific evaluation, and operational alerts. Validate every change on representative data before rollout.

## What are the current limitations?

The embedding is token-hash based; answers are extractive; evaluation is small and exact-match; injection and redaction are heuristic; confidence is illustrative; scanned PDFs have no OCR; review is unauthenticated; local cloud storage may be ephemeral. See [known limitations](known-limitations.md).
