# Phase 4 — Plan

Turn the spec into ordered tasks, and settle the code-level design with the user before any code is written.

## Steps

1. Read the spec, the code to change and the project's rule files. Use the scout skill when you need facts from many files.
2. Measure every fact that a rule or a design relies on and the code under change does not state: what another program draws, what a model or a service accepts, what applies when nothing was saved. Use a throwaway script, a browser or a real call, outside the repository, before the gate. Record each fact under Measured facts, with how and when you measured it. A fact that you cannot measure yet becomes a real-service check, and the task that relies on it names that check.
3. Read the references that the decisions need, and only those:
   - [design-patterns.md](../references/design-patterns.md), [solid-oop.md](../references/solid-oop.md) and [clean-architecture.md](../references/clean-architecture.md) for structure;
   - [clean-code.md](../references/clean-code.md) for naming, and [testing.md](../references/testing.md) for the test-case lists;
   - [rest-api.md](../references/rest-api.md) or [backend.md](../references/backend.md) when the change touches an API or a service;
   - the files under `../references/stacks/` and `../references/agents/` that match the project's dependency manifest, and [agent-principles.md](../references/agents/agent-principles.md) when the change builds an LLM agent.
   For a stack with no bundled file, look up its official documentation once and record the conventions in the plan header.
4. Ask the code-level design decisions. Each batch comes with a plain-text class diagram that marks what is new and what changes. They cover class and module structure; interfaces and abstractions; naming; design patterns, each with the problem it solves today, or "none needed"; data structures; and the error-handling strategy.
5. Write `plan.md` next to the spec, with the template below.
6. Self-check the plan:
   - every goal, rule and acceptance criterion of the spec maps to a task;
   - every task has its test cases and stands in one part;
   - no task is above 300 lines without a reason. List those tasks with this command, not by reading, then split each one it prints, or write the reason behind its size:
     `awk '/^### Task/{t=$0} /^- Size:/{n=$0; gsub(/,/,"",n); match(n,/[0-9]+/); if (substr(n,RSTART,RLENGTH)+0>300) print t " | " $0}' <plan>`
   - every fact that a rule or a design relies on is measured, or is behind a real-service check;
   - behavior that the tests cover only with a fake service, a fake model or no real rendering has a real-service check;
   - tasks are ordered by dependency, and each one leaves the test suite green;
   - no placeholder is left.
7. Commit the plan, with `Plan review: open` in its header.
8. Have the plan reviewed, once, before the user reads it: dispatch the plan reviewer as the section "Plan review" below says. Then:
   - Check each finding against the code yourself. Measure what is marked `(unverified)`, as step 2 says.
   - Correct the plan for each finding that holds. One that needs a change to the spec, or to an option the user chose, is a question instead.
   - Write `Plan review: <date>, <n> findings` into the header. Write each finding you left out, with your reason, and each open question into the section "Plan review". Commit all of it together, before you ask anything.
   A later change to the plan starts no new review.
9. Ask each open question of the section "Plan review" first. The answer approves that change: write it into the spec and the plan, take the question out, and commit. The gate of the spec does not repeat. When the user declines it, the spec stays as it is: write the question as a finding you left out, with the user's reason, and commit. Then give the user the path, a short summary, how many findings the review had and what they changed, and each finding you left out. Run the command of step 6 again, and name each task it prints with its reason, or say that there is none. Ask them to read the plan and approve. **Gate.**

## Plan review

Use the `reviewer` agent (`research` on Antigravity) with exactly this block. Every path is absolute.

```
Read the BRIEF file first, and follow it. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: plan-reviewer
BRIEF: <briefs/plan-reviewer.md, in this skill's folder>
WORKDIR: <the checkout that holds the plan>
REPOS: <only with several repositories: name and path of every other checkout>
SPEC: <the spec>
PLAN: <the plan>
```

- Model: `opus`. First run the `printenv` command of the paragraph "Models" of [phase 5](5-execute.md). When it shows `ANTHROPIC_DEFAULT_OPUS_MODEL` or `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`, choose as that paragraph says for a `complex` task. On Antigravity pass none.
- `NO BRIEF`: do what the skill file says. A model that does not exist: tell the user and ask for another alias; when `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`, say that `CLAUDE_CODE_SUBAGENT_MODEL` names it instead.
- Any other review without a verdict: dispatch it once more. When that fails too, write `Plan review: failed, <reason>` into the header, commit it, and say so at the gate.

## Template

```
# Plan: <title>

Spec: <path>. Status: draft | approved. Plan review: open | <date>, <n> findings | failed, <reason>.

## Commands
<test, lint and type-check commands, as this project runs them>

## Conventions
<what the project's rule files and the stack documentation require>

## Measured facts
| Fact | How it was measured | Date |
<"None" when there is no fact>

## Real-service checks
| Id | Do this, and expect this | After task | Needs | Who | Result |
<Needs: the name of a key, a login or a device. Who: craft or the user. Result: open, passed or waived, with the date. "None" when there is no check>

## Code-level decisions
C1 <decision, and the option the user chose>

## Class diagram
<plain text, the whole change; mark each item new or changed>

## Parts
| Part | Tasks | What works after it | Review |
<Part: 1, 2 and on. Review: `open`; `none` when the plan has one part>

## Tasks

### Task 1 — <goal>  `[ ]`
- Goal: <one sentence>
- Spec: <ids of the goals, rules and acceptance criteria this task implements>
- Size: ~<n> lines
- Files: create <paths>; modify <paths>
- Writers: <every path that writes the data, and why one is left out; only for a task that stores or derives data>
- Design: <class diagram and method signatures for this task>
- Pattern: <pattern and the problem it solves today> | none needed
- Test cases:
  - unit: <happy path; boundaries; invalid input; error paths>
  - integration: <each real collaboration across a boundary>
  - interactions: <of two changes in one request, their order, a value already saved, a value never set and the same request twice, the cases that apply; or "none", with the reason>
- References: core.md, <other files the builder and the reviewer must load>
- Complexity: normal | complex. Depends on: <task ids, or "none">
- Code: <real code only for a part that is hard to get right>

## Coverage
| Spec item | Task |

## Plan review
<each finding left out, with the reason, and each open question; or "nothing left out">
```

## Rules

- One task is one reviewable commit with one responsibility. Split a task that touches two.
- A part is a group of consecutive tasks of one repository, at most eight, after which something works on its own. A plan of up to three tasks has one part, unless it spans several repositories.
- `Size` estimates the added lines, code and tests together. Generated files, lock files, snapshots and data fixtures do not count. Split a task above 300 lines before the gate. Keep it whole only when a split would leave the test suite red, and say why.
- Find the writers of a task's data by a search of the code, not from memory. The task covers each path, or leaves it out with a reason.
- Name exact paths, class names and signatures. A builder with no other context must be able to do the task.
- A pattern with no problem behind it today is a finding. "None needed" is a valid answer. A reason about the future ("so that a database can replace it later") is not a problem of today.
- Mark a task `complex` when it carries concurrency, a migration, security, or a design the builder could plausibly get wrong.
- List references by need. Every listed file is read by the builder and by the reviewer.
