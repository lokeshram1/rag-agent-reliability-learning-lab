# Final two-minute presentation script

## 0:00–0:20 — Problem

“This project is an educational lab for document question answering. It focuses on a practical challenge: an assistant can sound confident while using weak evidence, missing citations, or unsafe instructions. The lab makes the whole path inspectable.”

## 0:20–0:45 — Show retrieval

“The app accepts PDF, Markdown, text, and JSON documents. I’ll search the seeded demo corpus first. Each result shows a similarity score and source metadata, so we can inspect what was retrieved before looking at an answer.”

## 0:45–1:05 — Show a grounded answer

“Now I’ll ask a question supported by the sample documents. The response is explicitly labeled Demo grounded response. This provider selects exact source sentences; it is not an external LLM. I can expand the citation to verify the source.”

## 1:05–1:25 — Show reliability and security

“The fixed evaluation suite measures retrieval, citation, evidence coverage, refusal, and confidence behavior. The security suite runs 15 deterministic probes. In the recorded demo runs, the evaluation cases passed 12 of 12 and security probes passed 15 of 15. Those are curated educational checks, not universal quality or security guarantees.”

## 1:25–1:45 — Show orchestration and review

“The agent workflow records each state and routes to answer, refuse, human review, or error. SQLite observability stores a question hash and step timing rather than routine question text or document contents. Review requests show a redacted question and answer, but demo reviewer identity is unverified.”

## 1:45–2:00 — Close

“This project helped me practice modular RAG design, evaluation, security thinking, and failure handling. For production I’d prioritize stronger retrieval, representative evaluation, authenticated access and review, and retention controls.”

## Audience emphasis

- **Technical hiring manager:** explain module boundaries, Chroma/SQLite data flow, exact citation checks, the 11-state workflow, tests, and operational gaps.
- **Nontechnical hiring manager:** emphasize visible sources, safe refusal, and a human-review route when the evidence is weak.
- **NextWork team member:** emphasize the 14 lesson sequence, browser exercises, portfolio artifacts, and learner-contributed benchmark cases.
