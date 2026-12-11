# Lesson 8: Hallucination detection

## Learning objective
Explain how the lab flags statements unsupported by cited evidence.

## Beginner-friendly explanation
The detector checks whether each answer sentence appears in its cited source. If it cannot match the sentence, it flags it for review. Refusals are not counted as hallucinations.

## Technical explanation
The deterministic checker extracts answer lines and citation IDs, verifies citation metadata against retrieved records, and compares claim text with excerpts/chunks. Unsupported statements or low evidence receive human-review status.

## Hands-on task
Expand an Evaluation Dashboard case and inspect its claim, support evidence, and missing-evidence reasons.

## Expected result
You can identify which source supports a claim or why the detector flagged it.

## Evidence or screenshot requirement
Capture a claim with supporting or missing-evidence details.

## Common errors
- Calling exact text matching a general fact checker.
- Treating “supported” as proof of independent truth.

## Troubleshooting guidance
Check claim, citation ID, document ID, and excerpt together. A paraphrase may be incorrectly flagged.

## Reflection question
How could paraphrase checking work without adding evaluator bias?

## Completion checklist
- [ ] I inspected a claim-level result.
- [ ] I understand refusals are not hallucinations.
- [ ] I recorded a detector limitation.
