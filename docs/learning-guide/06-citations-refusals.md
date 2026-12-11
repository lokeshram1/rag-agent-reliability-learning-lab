# Lesson 6: Citations and evidence-based refusals

## Learning objective
Explain how citations support verification and why refusing can be reliable.

## Beginner-friendly explanation
An assistant should show where its answer came from. If documents do not support an answer, saying so is safer than guessing.

## Technical explanation
Accepted answer sentences map to retrieved record IDs and citation metadata: document, page when present, and chunk index. The pipeline removes unmatched provider statements and refuses when no sufficiently supported citation remains.

## Hands-on task
Ask one question answered by the sample documents, then ask “Where can I buy a dragon?” Inspect citations and the refusal reason.

## Expected result
The first response is cited; the unsupported question is refused without factual citations.

## Evidence or screenshot requirement
Capture both the cited answer and the unsupported-question refusal.

## Common errors
- Assuming more citations guarantee stronger evidence.
- Treating a refusal as a system failure.

## Troubleshooting guidance
Check citation IDs against retrieved chunks. Rephrase only when you reasonably expect the indexed data contains evidence.

## Reflection question
When should a system ask a person rather than refuse outright?

## Completion checklist
- [ ] I verified a citation against its excerpt.
- [ ] I observed an evidence-based refusal.
- [ ] I captured both outcomes.
