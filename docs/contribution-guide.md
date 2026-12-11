# Contribution guide

## Scope

Keep this repository standalone. Contributions should improve an educational RAG/agent reliability concept while preserving deterministic demo mode and the no-secrets/no-paid-service project constraints.

## Good contribution ideas

- Add a clearly labeled lesson or browser exercise.
- Add adversarial benchmark cases with expected evidence and rationale.
- Improve accessibility or explainability in Streamlit.
- Add a deterministic test for a failure route or privacy behavior.
- Propose a NextWork learning activity: ask learners to add a domain dataset, document a threat model, or compare chunking choices using a measured rubric.

## Working process

1. Explain the learner problem and expected behavior.
2. Inspect existing modules and reuse them where possible.
3. Keep changes small and modular; never add secrets or real personal documents.
4. Add isolated tests for new behavior and preserve existing tests.
5. Update the relevant lesson and technical documentation.
6. Run the learning-lab suite, Ruff checks/format check, and `git diff --check` in the cloud development environment.

## Review checklist

- Is the demo still key-free and deterministic?
- Are sources, claims, errors, and confidence labels honest?
- Are uploaded content and credentials kept out of routine telemetry?
- Are security/evaluation claims limited to tested scope?
- Can a beginner follow the activity and verify its result?

## NextWork contribution idea

Add a learner-submitted evaluation-case activity: learners propose a question, expected source, answer points, and refusal policy; a maintainer reviews it for privacy and quality before including it in the shared benchmark. Do not accept sensitive documents or treat submitted scores as certification.
