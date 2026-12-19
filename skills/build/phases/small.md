# Small tier

One component and at most three tasks. Two gates, the design report and the combined file, plus the choice of mode in phase 5.

## Steps

1. **One brainstorm round.** Ask a single batch of questions for whatever is open: goal and scope, business rules, edge cases, approach, and the code-level decisions that are real choices. When nothing is open, ask nothing and state what you assumed. Find out from the code first what the code can answer.
2. **Design report.** Write it in chat, in the short form below, and ask the user to read it carefully. **Gate.**
3. **Branch and one file.** Ask the user: a new worktree, or the current checkout? Recommend a worktree when the current checkout has uncommitted work. Put a new worktree where the repository keeps its worktrees, otherwise in a folder inside the repository that git ignores; add that folder to `.git/info/exclude` when nothing ignores it yet. Create the branch from the default branch, updated from the remote first, unless the user names another base. Name it by the repository's convention, otherwise `<type>/<slug>`. Do all later work in that checkout. Write `docs/dev/<YYYY-MM-DD>-<slug>/spec-plan.md` with the template below, or in the place where the repository keeps its specs. Check that every rule and acceptance criterion maps to a task, that every task has test cases, and that no placeholder is left. Commit it, without pushing. Give the user the path and a short summary, and ask them to read it and approve. **Gate.**
4. **Execute.** Read [5-execute.md](5-execute.md) and follow it, with the combined file as both `SPEC` and `PLAN`.
5. **Finish.** When every task is ticked, and not earlier, read [6-finish.md](6-finish.md) and follow it.

When a fourth task or a second component appears, stop and propose the full tier.

## Design report, short form

```
# Design report: <title>

Goal: <one or two sentences>
Scope: <in, and out>
Rules and edge cases: <list>
Approach: <what will be built, and why this way; a rejected alternative in one line if there was one>
Class diagram: <plain text; mark each class, interface or module new or changed, with its main public methods>
Code-level decisions: <structure, naming, pattern or "none needed", error handling>
Tests: <unit and integration cases in one line each>
```

End the report with: "Please read this design carefully. Reply `approved` to continue, or tell me what to change."

## Template of the combined file

```
# <Title>

Date: <YYYY-MM-DD>. Branch: <name>. Status: draft | approved.

## Context and goal
<why, and what exists today>

## Rules and acceptance criteria
R1 <rule>
AC1 <observable, testable statement>

## Design
<components, class diagram, code-level decisions, error handling>

## Commands and conventions
<test, lint and type-check commands, as this project runs them; what the project's rule files and the stack require>

## Tasks

### Task 1 — <goal>  `[ ]`
- Goal: <one sentence>
- Spec: <ids of the rules and acceptance criteria this task implements>
- Files: create <paths>; modify <paths>
- Design: <signatures for this task>
- Pattern: <pattern and the problem it solves today> | none needed
- Test cases:
  - unit: <happy path; boundaries; invalid input; error paths>
  - integration: <each real collaboration across a boundary>
- References: core.md, <other files the builder and the reviewer must load>
- Complexity: normal | complex. Depends on: <task ids, or "none">
```

Pick the references for the tasks from `../references/` by what the change touches. Read one only when a decision needs it. For a stack with no bundled file, look up its official documentation once and record its conventions in the file.
