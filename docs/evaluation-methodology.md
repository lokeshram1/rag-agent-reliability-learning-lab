# Evaluation methodology

## Dataset

`sample_data/rag_evaluation_cases.json` contains 12 curated deterministic cases. Each defines a question, expected answer points, expected source IDs, refusal expectation, and minimum relevance score. Evaluation uses seeded demo documents only; uploaded files cannot alter benchmark results.

## Measures

- Retrieval: expected-source recall above each case's relevance threshold.
- Citations: answer claims must point to valid retrieved records and match their evidence.
- Evidence coverage: expected points must be present in the answer and cited source.
- Refusal: refusal behavior must match the case expectation.
- Unsupported claims: exact claim-to-evidence checks.
- Confidence behavior: illustrative confidence follows the fixed case rules.
- Latency and retrieved chunk count: reported descriptively, not as quality proof.

The overall educational score weights retrieval 20%, citation correctness 15%, evidence coverage 20%, refusal accuracy 15%, unsupported-claim score 20%, and confidence behavior 10%.

## Reproducibility and interpretation

Dataset order and report serialization are stable; measured latency can vary. The observed Stage 5 demo run scored 12/12 cases and 100% on its configured educational measures. Treat this as a smoke-test result for a tiny curated dataset, not general answer accuracy.

## Limitations

There is no LLM judge. Hash embeddings and exact text comparisons miss semantic nuance, paraphrases, and out-of-distribution errors. See [known limitations](known-limitations.md).
