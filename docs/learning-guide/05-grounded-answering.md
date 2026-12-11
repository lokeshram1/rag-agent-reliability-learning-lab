# Lesson 5: Grounded question answering

## Learning objective
Trace how retrieved passages become a grounded response.

## Beginner-friendly explanation
Grounding ties each answer statement to source text. This demo copies evidence sentences instead of asking a model to paraphrase, making the relationship easy to inspect.

## Technical explanation
The pipeline retrieves chunks, calls a provider interface, keeps only verbatim statements whose record IDs match retrieved chunks, creates citations, calculates illustrative confidence, and applies insufficient-evidence rules.

## Hands-on task
Ask “Limit agent tools and keep a human in control.” Open Citations and Retrieved context and compare each answer sentence with the excerpt.

## Expected result
The answer is labeled “Demo grounded response” and includes citations to retrieved chunks.

## Evidence or screenshot requirement
Capture the answer and its expanded citation/source excerpt.

## Common errors
- Describing extractive selection as generative AI.
- Assuming citation markers prove the claim is supported.

## Troubleshooting guidance
If the app refuses, inspect Retrieved context and use a question aligned with an indexed passage. Refusal can be correct.

## Reflection question
What tradeoff does verbatim extraction make compared with fluent synthesis?

## Completion checklist
- [ ] I received a demo-labeled response.
- [ ] I checked it against its source.
- [ ] I saved evidence.
