# Lesson 2: What is RAG?

## Learning objective
Explain how retrieval-augmented generation connects questions to source material.

## Beginner-friendly explanation
RAG looks up useful passages before answering. It is like an open-book response: show which pages support the answer, and admit when the book does not contain it.

## Technical explanation
The pipeline embeds the query, searches for chunks, selects supported sentences, validates them against retrieved text, attaches citations, calculates illustrative evidence-match confidence, and refuses when evidence checks fail. This lab extracts sentences; it does not use an LLM.

## Hands-on task
Search “How should an agent use tools safely?” in Retrieval explorer, then ask a related question in Grounded RAG Chat.

## Expected result
The explorer returns ranked chunks; chat returns a demo-labeled cited answer or refusal.

## Evidence or screenshot requirement
Capture one result with source metadata and one answer with its citation expander.

## Common errors
- Assuming retrieval alone validates an answer.
- Calling this deterministic demo a complete generative RAG system.

## Troubleshooting guidance
Use terms found in the fictional demo documents. Inspect Retrieved context before interpreting the answer.

## Reflection question
What if the system retrieves a relevant-looking but incorrect passage?

## Completion checklist
- [ ] I observed retrieval and a grounded response.
- [ ] I compared answer text to evidence.
- [ ] I saved the screenshots.
