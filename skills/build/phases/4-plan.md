# Phase 4 — Plan

Turn the spec into ordered tasks, and settle the code-level design with the user before any code is written.

## Steps

1. Read the spec, the code to change and the project's rule files. Use the scout skill when you need facts from many files.
2. Read the references that the decisions need, and only those:
   - [design-patterns.md](../references/design-patterns.md), [solid-oop.md](../references/solid-oop.md) and [clean-architecture.md](../references/clean-architecture.md) for structure;
   - [clean-code.md](../references/clean-code.md) for naming, and [testing.md](../references/testing.md) for the test-case lists;
   - [rest-api.md](../references/rest-api.md) or [backend.md](../references/backend.md) when the change touches an API or a service;
   - the files under `../references/stacks/` and `../references/agents/` that match the project's dependency manifest, and [agent-principles.md](../references/agents/agent-principles.md) when the change builds an LLM agent.
   For a stack with no bundled file, look up its official documentation once and record the conventions in the plan header.
3. Ask the code-level design decisions. Each batch comes with a plain-text class diagram that marks what is new and what changes:
   - class and module structure;
   - interfaces and abstractions;
   - naming;
   - design patterns, each with the problem it solves today, or "none needed";
   - data structures;
   - error-handling strategy.
4. Write `plan.md` next to the spec, with the template below.
5. Self-check the plan:
   - every goal, rule and acceptance criterion of the spec maps to a task;
   - every task has its test cases;
   - tasks are ordered by dependency, and each one leaves the test suite green;
   - no placeholder is left.
6. Commit the plan. Give the user the path and a short summary, and ask them to read it and approve. **Gate.**

## Template

```
# Plan: <title>

Spec: <path>. Status: draft | approved.

## Commands
<test, lint and type-check commands, as this project runs them>

## Conventions
<what the project's rule files and the stack documentation require>

## Code-level decisions
C1 <decision, and the option the user chose>

## Class diagram
<plain text, the whole change; mark each item new or changed>

## Tasks

### Task 1 — <goal>  `[ ]`
- Goal: <one sentence>
- Spec: <ids of the goals, rules and acceptance criteria this task implements>
- Files: create <paths>; modify <paths>
- Design: <class diagram and method signatures for this task>
- Pattern: <pattern and the problem it solves today> | none needed
- Test cases:
  - unit: <happy path; boundaries; invalid input; error paths>
  - integration: <each real collaboration across a boundary>
- References: core.md, <other files the builder and the reviewer must load>
- Complexity: normal | complex. Depends on: <task ids, or "none">
- Code: <real code only for a part that is hard to get right>

## Coverage
| Spec item | Task |
```

## Rules

- One task is one reviewable commit with one responsibility. Split a task that touches two.
- Name exact paths, class names and signatures. A builder with no other context must be able to do the task.
- A pattern with no problem behind it today is a finding. "None needed" is a valid answer. A reason about the future ("so that a database can replace it later") is not a problem of today.
- Mark a task `complex` when it carries concurrency, a migration, security, or a design the builder could plausibly get wrong.
- List references by need. Every listed file is read by the builder and by the reviewer.
