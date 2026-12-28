# Small tier

One component and at most three tasks. Three gates: the design report, the combined file and the choice of mode in phase 5.

## Steps

1. **One brainstorm round.** Ask a single batch of questions for whatever is open: goal and scope, business rules, edge cases, approach, and the code-level decisions that are real choices. When nothing is open, ask nothing and state what you assumed. Find out from the code first what the code can answer.
2. **Design report.** Write it in chat, in the short form below, and ask the user to read it carefully. **Gate.**
3. **Branch and one file.** Create the branch by the rule "Branch" in section 3 of the skill file: ask about the worktree first. Write `docs/dev/<YYYY-MM-DD>-<slug>/spec-plan.md` with the template below, or in the place where the repository keeps its specs. Fill the sections Parts, Measured facts and Real-service checks, and the task lines `Size`, `Writers` and `interactions`, as step 2, the template, the self-check and the Rules of [4-plan.md](4-plan.md) say. Check that every rule and acceptance criterion maps to a task, that every task has test cases, and that no placeholder is left. Run the size command of that self-check on the file, and do with each task it prints what the self-check says. Commit it, without pushing. When a task is `complex`, have the file reviewed now, as step 8 of [4-plan.md](4-plan.md) says; when the first `complex` task appears through a change at this gate, commit that change with `Plan review: open` and do it then, but never in phase 5. Ask the open questions of the review first, as step 9 there says. Give the user the path, a short summary, the result of that review, and each task above 300 lines with its reason, or that there is none, as step 9 there says, and ask them to read the file and approve. **Gate.**
4. **Execute.** Read [5-execute.md](5-execute.md) and follow it, with the combined file as both `SPEC` and `PLAN`.
5. **Finish.** When phase 5 has ended, and not earlier, read [6-finish.md](6-finish.md) and follow it.

When a fourth task or a second component appears, stop and propose the full tier. A task that phase 5 splits off another, such as `Task 2b`, does not count as a fourth task.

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

Date: <YYYY-MM-DD>. Branch: <name>. Status: draft | approved. Plan review: none | open | <date>, <n> findings | failed, <reason>.
<"none" when no task is `complex` at the gate of this file, otherwise "open" until the review>

## Context and goal
<why, and what exists today>

## Rules and acceptance criteria
R1 <rule>
AC1 <observable, testable statement>

## Design
<components, class diagram, code-level decisions, error handling>

## Commands and conventions
<test, lint and type-check commands, as this project runs them; what the project's rule files and the stack require>

## Measured facts
| Fact | How it was measured | Date |
<"None" when there is no fact>

## Real-service checks
| Id | Do this, and expect this | After task | Needs | Who | Result |
<"None" when there is no check>

## Parts
| Part | Tasks | What works after it | Review |
<One part, with `Review` `none`; with several repositories, more parts, each with `Review` `open`>

## Tasks

### Task 1 — <goal>  `[ ]`
- Goal: <one sentence>
- Spec: <ids of the rules and acceptance criteria this task implements>
- Size: ~<n> lines
- Files: create <paths>; modify <paths>
- Writers: <paths; only for a task that stores or derives data>
- Design: <signatures for this task>
- Pattern: <pattern and the problem it solves today> | none needed
- Test cases:
  - unit: <happy path; boundaries; invalid input; error paths>
  - integration: <each real collaboration across a boundary>
  - interactions: <cases, or "none", with the reason>
- References: core.md, <other files the builder and the reviewer must load>
- Complexity: normal | complex. Depends on: <task ids, or "none">

## Plan review
<only after a review: each finding left out, with the reason, and each open question; or "nothing left out">
```

Pick the references for the tasks from `../references/` by what the change touches. Read one only when a decision needs it. For a stack with no bundled file, look up its official documentation once and record its conventions in the file.
