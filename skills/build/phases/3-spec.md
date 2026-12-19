# Phase 3 — Spec

Write down what was agreed, on its own branch, so the plan and the review have one source of truth.

## Steps

1. Ask the user: a new worktree, or the current checkout? Recommend a worktree when the current checkout has uncommitted work. Put a new worktree where the repository keeps its worktrees, otherwise in a folder inside the repository that git ignores; add that folder to `.git/info/exclude` when nothing ignores it yet.
2. Create the branch from the default branch, updated from the remote first, unless the user names another base. Use the repository's naming convention (CONTRIBUTING, recent branch names). Without one, use `<type>/<slug>` with a type such as `feat`, `fix`, `refactor`, `chore` or `docs`. One branch per spec. Do all later work in that checkout.
3. Write `docs/dev/<YYYY-MM-DD>-<slug>/spec.md` with today's date, `Status: draft` and the template below. When the repository keeps its specs elsewhere, use that place.
4. Self-check the spec:
   - every decision from discovery and from the design report is in it;
   - no two statements contradict each other;
   - no placeholder is left: no "TBD", no "etc.", no "as appropriate";
   - every acceptance criterion can be checked by a test.
5. Commit the spec. Do not push.
6. Give the user the path and at most five lines on what the spec holds and what differs from the design report. Ask them to read it and approve. **Gate.**

## Template

```
# <Title>

Date: <YYYY-MM-DD>. Branch: <name>. Status: draft | approved.

## Context
<why this work exists, and what exists today>

## Goals and non-goals
G1 <goal>
Non-goals: <list>

## Business rules
R1 <rule>

## Acceptance criteria
AC1 <observable, testable statement>

## Architecture
<components, boundaries and dependencies, data flow, data model; plain-text diagrams>

## Contracts
<endpoints, events and schemas, with request, response and error shapes>

## Error handling
<each failure, where it is handled, what the caller sees>

## Test strategy
<unit and integration scope; what cannot be automated and why>

## Open questions
<"None", or each question with who answers it>
```

## Rules

- Write full sentences. Number goals, rules and acceptance criteria so the plan and the review can cite them.
- The spec says what and why. How it is built belongs to the plan: no class names, no code.
- An open question that affects the design is closed before the gate. Ask it now.
- On a change request, edit the spec, commit the change, say what changed, and ask again.
