# Phase 4 — Plan

Turn the spec into ordered tasks complete enough to build cleanly on the first pass without post-implementation fix waves.

## Steps

1. Read the spec, the project's rule files, and **every file the plan will modify — plus its direct callers, data writers, and one neighbor of each new file — before drafting any task**. Use `craft:scout` for broad searches. Never write paths, signatures, or edit plans from memory.
2. Measure every fact that a rule or design relies on and the code does not state (external output, service limits, empty-state defaults) with a throwaway script or real call outside the repository before the gate. Record each under `Measured facts` with how and when it was measured. Any fact you cannot measure yet becomes a real-service check named by the task that relies on it.
3. Read only the references the decisions need:
   - [design-patterns.md](../references/design-patterns.md), [solid-oop.md](../references/solid-oop.md), and [clean-architecture.md](../references/clean-architecture.md) for structure;
   - [clean-code.md](../references/clean-code.md) for naming, and [testing.md](../references/testing.md) for test-case lists;
   - [rest-api.md](../references/rest-api.md) or [backend.md](../references/backend.md) when touching an API or service;
   - matching files under `../references/stacks/` and `../references/agents/`, and [agent-principles.md](../references/agents/agent-principles.md) for LLM agents.
   For an unlisted stack, check official documentation once and record its conventions in the plan header.
4. Ask the code-level design decisions (in batches of at most four, with a plain-text class diagram marking new and changed items): module/class structure, interfaces, naming, design patterns (with the present problem each solves, or "none needed"), data structures, and error handling.
5. Write `plan.md` next to the spec using the template below. Scale the number of tasks naturally to the spec's complexity (one task or many).
6. Self-check the plan for first-pass completeness:
   - every goal, rule, and acceptance criterion of the spec maps to concrete tasks and tests;
   - every data writer, direct caller, and external contract is covered or excluded with a reason;
   - error paths, null/empty/boundary inputs, concurrency or lifecycle races, and auth/config/env wiring are explicit in task designs and test cases;
   - every task has one clear responsibility, exact paths and signatures, test cases, and a place in one part;
   - every relied-on fact is measured or behind a real-service check, and fake-covered behavior has a real-service check;
   - tasks are ordered by dependency, each leaves the test suite green, and no placeholder remains.
7. Commit the plan with `Plan review: open` in its header.
8. Run the plan review once before the user reads it (see "Plan review" below). Then:
   - verify each finding against the code yourself, measuring any `(unverified)` item as step 2 says;
   - update the plan for every finding that holds (turn any finding that changes the spec or a user choice into an open question instead);
   - write `Plan review: <date>, <n> findings` in the header, record any left-out finding with its reason and any open question under `## Plan review`, and commit before asking.
   A later edit to the plan starts no new review.
9. Ask any open questions from `## Plan review` first. Approved answers update the spec and plan in one commit (spec gate does not repeat); declined ones become left-out findings with the user's reason. Then give the user the path, a short summary, the review count and what changed, and any left-out findings. Ask them to read the plan and approve. **Gate.**

## Plan review

Dispatch `reviewer` (`research` on Antigravity) with this block. Every path is absolute.

```
Read the BRIEF file first, and follow it. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: plan-reviewer
BRIEF: <briefs/plan-reviewer.md, in this skill's folder>
WORKDIR: <the checkout that holds the plan>
REPOS: <only with several repositories: name and path of every other checkout>
SPEC: <the spec>
PLAN: <the plan>
```

- Run `printenv CLAUDE_CODE_SUBAGENT_MODEL_FORCE CLAUDE_CODE_SUBAGENT_MODEL`. On Claude Code, pass `model: opus` and `effort: high` (omit `model` when `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`). On Antigravity, pass neither.
- On `NO BRIEF`: follow the skill file. On an invalid model error: report the failing alias (or `CLAUDE_CODE_SUBAGENT_MODEL` when forced) and ask; never fall back silently.
- On an empty reply or missing `VERDICT:`: dispatch once more; if that fails too, write `Plan review: failed, <reason>` in the header, commit, and report at the gate.

## Template

```
# Plan: <title>

Spec: <path>. Status: draft | approved. Plan review: open | <date>, <n> findings | failed, <reason>.

## Commands
<test, lint, and type-check commands as this project runs them>

## Conventions
<what the project's rule files and stack conventions require>

## Measured facts
| Fact | How it was measured | Date |
<"None" when there is no fact>

## Real-service checks
| Id | Do this, and expect this | After task | Needs | Who | Result |
<Needs: key, login, or device name. Who: craft or user. Result: open, passed, or waived with date. "None" if none>

## Code-level decisions
C1 <decision and chosen option>

## Class diagram
<diagram of the whole change; mark each item new or changed>

## Parts
| Part | Tasks | What works after it | Review |
<Part: 1, 2, ... Review: `open`, or `none` when the plan has one part>

## Tasks

### Task 1 — <goal>  `[ ]`
- Goal: <one sentence>
- Spec: <ids of goals, rules, and acceptance criteria this task implements>
- Files: create <paths>; modify <paths>
- Writers: <every path that writes the data, or why one is left out; for tasks that store or derive data>
- Design: <exact classes, signatures, error handling, and wiring for this task>
- Pattern: <pattern and the present problem it solves> | none needed
- Test cases:
  - unit: <happy path; boundaries; null/empty/invalid input; error and recovery paths>
  - integration: <each real collaboration across a boundary>
  - interactions: <two changes in one request, order, saved vs. unset value, duplicate/concurrent calls; or "none" with reason>
- References: core.md, <other files the builder and reviewer must load>
- Complexity: normal | complex. Depends on: <task ids, or "none">
- Code: <real code only for a part that is hard to get right>

## Coverage
| Spec item | Task |

## Plan review
<each finding left out with its reason, and each open question; or "nothing left out">
```

## Rules

- One task is one reviewable commit with one clear responsibility. Split a task that mixes two responsibilities, not by an arbitrary line limit.
- A part is a group of consecutive tasks of one repository, at most eight, after which something works on its own. A plan of up to three tasks has one part unless it spans several repositories.
- Find data writers and direct callers by searching the code, never from memory.
- Name exact paths, class names, signatures, and wiring. A builder with no other context must be able to implement the task cleanly on the first try.
- A pattern with no present problem is a finding. "None needed" is valid.
- Mark a task `complex` when it involves concurrency, migration, security, or a design easy to get wrong.
- List references by need; every listed file is read by the builder and reviewer.
