# Lesson 7: RAG evaluation

## Learning objective
Interpret a deterministic benchmark and explain what its scores show and do not show.

## Beginner-friendly explanation
Evaluation is a repeatable set of questions with expected evidence and outcomes. It helps compare behavior on known cases; it cannot prove every future answer is correct.

## Technical explanation
The 12-case dataset measures retrieval relevance, citation correctness, evidence coverage, refusal accuracy, unsupported claims, confidence behavior, latency, and retrieved chunk counts. Its fixed weighted score is educational, not calibrated.

## Hands-on task
Run Evaluation Dashboard. Expand cases and download the JSON report.

## Expected result
The dashboard displays aggregate metrics and case-level explanations. Quality behavior is repeatable; latency can vary.

## Evidence or screenshot requirement
Capture aggregate metrics and one expanded case.

## Common errors
- Reporting the score as universal accuracy.
- Comparing runtime latency across machines as identical conditions.

## Troubleshooting guidance
Check expected sources and thresholds. The benchmark uses seeded demo documents, not uploaded files.

## Reflection question
Which missing case would most improve the benchmark for your use case?

## Completion checklist
- [ ] I ran the benchmark.
- [ ] I inspected a case explanation.
- [ ] I can name one score limitation.
