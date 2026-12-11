# Lesson 11: Observability and tracing

## Learning objective
Explain how workflow behavior can be inspected without putting full questions in routine logs.

## Beginner-friendly explanation
Observability shows what the app did and how long it took. A trace records step outcomes; summary metrics show patterns across runs.

## Technical explanation
SQLite stores run ID, SHA-256 question hash, timestamp, decision, confidence, retrieved count, citation/security flags, total and per-step latency, step status, error category, and review status. Routine telemetry omits step inputs/outputs and document content.

## Hands-on task
Run two questions. Inspect Observability Dashboard, select a run in Run Details, and compare step timings.

## Expected result
Each run has a distinct ID/hash; counts and average latency update. App-instance resets may clear the local database.

## Evidence or screenshot requirement
Capture recent runs and the step table for one run.

## Common errors
- Assuming a hash can never be linked to its author.
- Expecting production alerts from this dashboard.

## Troubleshooting guidance
Check the app's current data directory. The demo's hosted SQLite storage is ephemeral.

## Reflection question
What extra signal could help diagnose retrieval without storing document text?

## Completion checklist
- [ ] I viewed aggregates.
- [ ] I inspected one run's steps.
- [ ] I understand what routine telemetry omits.
