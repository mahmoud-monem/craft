# Phase 1 — Discovery

Agree on what to build and why. Business questions only: no architecture and no code.

## Steps

1. Restate the request in two or three sentences. List what the request and the repository already settle.
2. Find out what the code can tell you before you ask. When a question depends on how the system behaves today, search inline or use the scout skill first. Never ask the user something the code answers.
3. Ask what is still open, in this order:
   - **Goal and users.** Who uses it, which problem it solves, what success looks like.
   - **Scope and non-goals.** What is in, and what is deliberately left out.
   - **Business rules.** Calculations, permissions, states and transitions, limits.
   - **Edge cases and failure behavior.** Empty, duplicate, concurrent and partly failed cases, and what the user sees in each.
   - **Acceptance criteria.** Observable statements that a test can check.
   - **Constraints.** Performance, security, compatibility, migration, deadlines.
4. After each batch, record the decisions and ask only what is still open.
5. When no business question is open, write the summary below and go to phase 2. There is no gate here; the user corrects the summary if it is wrong.

## Rules

- Skip a topic the request already answers, and state what you took from it.
- Decide by convention where one exists, and state the assumption instead of asking.
- A technology question belongs here only when it is a business constraint, such as "it must run on the existing database".
- Word each option as behavior the user can observe. Components, interfaces and libraries are design, and wait for phase 2.
- When discovery shows several independent deliverables, propose one spec per deliverable.
- When nothing is open after reading the request, say so and write the summary. Do not invent questions.

## Summary

```
Goal: <one or two sentences>
Users: <who, and what they need>
In scope: <list>
Out of scope: <list>
Business rules: R1 <rule>; R2 <rule>
Edge cases and failures: <case and expected behavior, one per line>
Acceptance criteria: AC1 <testable statement>; AC2 <...>
Constraints: <list, or "none stated">
Assumptions: <what you decided without asking>
```
