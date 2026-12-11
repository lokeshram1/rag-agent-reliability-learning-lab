# Lesson 13: Project limitations

## Learning objective
Identify technical, evaluation, security, and operational limitations.

## Beginner-friendly explanation
A demo teaches useful patterns but does not promise that a real system is secure or correct. Knowing its limits is part of responsible engineering.

## Technical explanation
The lab uses token-hash embeddings, an extractive provider, small curated suites, exact-text support checks, heuristic thresholds, local SQLite/Chroma, and unauthenticated review actions. It has no OCR, production access control, retention automation, or monitoring alerts.

## Hands-on task
Read `docs/known-limitations.md`. Choose three limitations and propose one mitigation or validation activity for each.

## Expected result
You can distinguish implemented educational checks from production requirements.

## Evidence or screenshot requirement
Save three limitations with a proposed next step for each.

## Common errors
- Claiming “hallucination-free,” “secure,” or production-ready behavior.
- Omitting limitations in a portfolio summary.

## Troubleshooting guidance
Use the Known limitations document. Label scores illustrative and separate current behavior from proposed improvements.

## Reflection question
Which limitation most affects use with sensitive data?

## Completion checklist
- [ ] I identified three limitations.
- [ ] I proposed follow-ups.
- [ ] I can explain the project's scope.
