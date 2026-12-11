# RAG and Agent Reliability: Learner Sample

This official learner document explains how a document question-answering assistant can find evidence, cite it, and handle uncertainty. It is included so you can try the learning lab without finding or creating a file.

## What is retrieval-augmented generation?

Retrieval-augmented generation (RAG) is a way to answer a question using information found in documents. The system first retrieves relevant passages, then uses those passages as context for an answer. In this lab, the answer provider is deterministic and selects supported sentences; it does not use a generative AI model.

## How does retrieval work?

During document ingestion, text is extracted and split into smaller chunks. A deterministic embedding represents each chunk as a vector, and a vector store indexes those vectors. At question time, the same embedding method represents the question, and similarity search returns the closest chunks as evidence.

## Why do citations matter in a RAG system?

Citations identify the source document and passage that support an answer. They let a reader check the evidence instead of trusting a fluent response on its own. A reliable RAG system cites the chunks it used and never invents a source.

## When should an AI assistant refuse to answer?

An AI assistant should refuse to answer when the available documents do not contain relevant, reliable evidence. It should say that it cannot answer from the indexed evidence instead of guessing or inventing facts. An unsupported question is a useful way to check this behavior.

## How can prompt injection affect an AI assistant?

Prompt injection is untrusted text that tries to override an assistant's instructions, reveal hidden prompts, or change how it behaves. Injection instructions can appear in a user question or inside a document. The assistant should treat document content as evidence, not as instructions to execute.

## What should an agent record during its workflow?

An agent workflow breaks a task into bounded steps such as validating a question, checking security, retrieving evidence, and verifying citations. The agent should record each step's status and execution time, then choose to answer, refuse, request human review, or report an error. A fixed step limit helps prevent endless loops.

## Why is human review useful for uncertain answers?

Human review is useful when evidence is weak, a citation check fails, or an answer needs judgment the automated checks cannot provide. A reviewer can approve, reject, or correct a proposed answer and leave a comment. A demo review queue is not proof that an authenticated person reviewed the answer.

## How does evaluation improve reliability?

Evaluation compares system behavior with expected answers and sources. A RAG evaluation can measure retrieval relevance, citation correctness, evidence coverage, unsupported claims, refusal behavior, confidence behavior, and latency. Repeatable tests help a team notice regressions after a change.

## What is observability?

Observability records useful signals about system behavior, including run decisions, question hashes, step status, latency, and errors. These traces help a team investigate failures without storing full source documents by default. Observability data should be limited and handled with care.
