# Lesson 10: Reliable agent workflows

## Learning objective
Read a state-machine trace and explain its final decision.

## Beginner-friendly explanation
An agent workflow divides a task into named steps. It can stop when a check fails rather than jumping directly from question to answer.

## Technical explanation
The 11-state engine validates input, checks injection, classifies, retrieves, evaluates relevance, generates a grounded response, verifies evidence/citations, calculates confidence, and routes to ANSWER, REFUSE, HUMAN_REVIEW, or ERROR.

## Hands-on task
Run one supported and one unsupported question. Compare step statuses and final decisions.

## Expected result
Supported questions reach verification; unsafe or unsupported questions stop early and mark later states skipped.

## Evidence or screenshot requirement
Capture an answer trace and a refusal trace.

## Common errors
- Treating a fixed workflow as autonomous planning.
- Assuming the demo executes tools or external actions.

## Troubleshooting guidance
Read the first non-success state and its output. Error details expose a safe category, not private exception content.

## Reflection question
Which state needs the strongest monitoring in a higher-risk workflow?

## Completion checklist
- [ ] I inspected two routes.
- [ ] I can name the four decisions.
- [ ] I recorded one failure boundary.
