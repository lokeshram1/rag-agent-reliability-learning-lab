# Lesson 12: Human review

## Learning objective
Describe when a run is routed for review and how a review action is recorded.

## Beginner-friendly explanation
If evidence is borderline or checks are uncertain, the system can pause for a person to inspect the proposed response instead of treating it as ready.

## Technical explanation
HUMAN_REVIEW creates a SQLite request with redacted question/answer, confidence, reason, and source metadata. A reviewer can approve, reject, or correct with comments; decision and timestamp appear in history.

## Hands-on task
Use a question that routes to review. Approve or correct it in Human Review Queue and inspect Review history.

## Expected result
The pending item leaves the queue and history records the action. The label says the demo reviewer identity is unverified.

## Evidence or screenshot requirement
Capture a pending item and completed history record. Exclude sensitive content.

## Common errors
- Treating approval as proof of identity or qualifications.
- Expecting a correction to train a model or change source documents.

## Troubleshooting guidance
Corrections require non-empty text. Each request can be completed once; check pending items before retrying.

## Reflection question
What qualifications and audit controls would a real review process need?

## Completion checklist
- [ ] I completed a review action.
- [ ] I inspected its timestamp/comment.
- [ ] I understand the demo does not authenticate reviewers.
