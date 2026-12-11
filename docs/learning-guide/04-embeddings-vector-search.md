# Lesson 4: Embeddings and vector search

## Learning objective
Explain how vector similarity can find related text.

## Beginner-friendly explanation
An embedding represents text as numbers. Search compares a question's numbers with document numbers and returns nearby items. This demo uses token hashing so it runs without a downloaded model.

## Technical explanation
Queries and chunks use the same deterministic 128-dimension token-hash embedding. Chroma uses cosine distance, and displayed similarity equals one minus distance. This is a teaching approximation, not a trained semantic embedding.

## Hands-on task
Search the same topic with two phrasings, change top-k, and compare the scores and ranked passages.

## Expected result
Fixed corpus and query produce repeatable results, though token overlap may cause surprising rankings.

## Evidence or screenshot requirement
Capture both phrasings and note one change in result order.

## Common errors
- Reading a larger distance as a better match.
- Expecting synonym or context understanding from token hashes.

## Troubleshooting guidance
Use terms from sample documents, inspect similarity and distance, and increase top-k to see more candidates.

## Reflection question
What embedding model and evaluation data would be needed for a real domain?

## Completion checklist
- [ ] I compared two phrasings.
- [ ] I understand similarity versus distance.
- [ ] I recorded a ranking observation.
