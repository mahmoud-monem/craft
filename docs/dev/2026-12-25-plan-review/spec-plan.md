# Review the plan before it is approved

Date: 2026-12-25. Branch: feat/plan-review. Status: draft.

## Context and goal

In phase 4 the author of the plan checks it, and the first independent look comes after the code of a task is written. In six measured runs with craft versions before #6, about half of the 110 blocker and major findings came from the plan: a path that writes the data, a fact about existing behavior or a combination of cases that it had missed. #6 made the plan ask for all three. Its author still checks the answers alone.

Goal: a fresh reviewer compares the plan with the code before the user is asked to approve it.

Not in this change: marking plan gaps in task reviews, and a question about one spec per deliverable. Both wait until a real run with #6 shows that they are needed.

## Rules and acceptance criteria

R1 After the plan is committed as a draft, and before its gate, one fresh reviewer compares it with the code.
R2 Craft checks each finding against the code, corrects the plan for those that hold, and commits the corrections. It never drops a finding silently.
R3 A finding that needs a change to the spec, or to an option the user chose, goes to the user as a question at the gate.
R4 The review runs once per plan. Neither the corrections nor a later change to the plan start another one.
R5 The full tier always has this review. The small tier has it when a task is marked `complex`.
R6 The reviewer runs on the strongest Claude model that can be placed, normally `opus`.
R7 A plan review belongs to planning, so the run report leaves it out: it does not start a run, and its time and cost are not counted.

AC1 In the full tier, the session dispatches the plan review after the commit of the draft and before it asks for approval (R1, R5).
AC2 When the review names a writer that the plan missed, the plan that the user is asked to approve covers it, and the message at the gate says so (R2).
AC3 In the small tier, a file with a `complex` task is reviewed, and a file without one is not (R5).
AC4 A session that holds a plan review and then a run reports the same numbers as the run alone (R7).
AC5 A session that holds only a plan review adds nothing to the run (R7).

## Design

```
phase 4    self-check → commit the draft → plan review → correct, commit → gate
small tier the same, only when a task is `complex`

briefs/plan-reviewer.md            new      what the reviewer reads, checks and reports
phases/4-plan.md                   changed  step 7 and the dispatch block
phases/small.md                    changed  step 3 names the condition
scripts/run_report/dispatch.py     changed  DispatchBlock.parse(prompt) -> DispatchBlock | None
                                            None also for a plan review
checker/config.py                  changed  requires the new brief
README.md                          changed  describes the review
```

No class is added, and no signature changes.

- D1 A brief of its own, not a third scope of `reviewer.md`: it has no diff and no references to read, and it checks other things.
- D2 The dispatch block says `ROLE: plan-reviewer`. `parse` returns `None` for it, which is what it returns for a prompt that belongs to no run.
- D3 No second review of the corrections. The user reads the plan next, and every task still gets its own review.
- D4 With several repositories there is one plan review. `WORKDIR` is the home, and a `REPOS` line names the other checkouts, as in a branch review.

## Commands and conventions

- Tests: `uv run pytest -q`. Structure: `uv run python -m checker .` Lint: `uvx ruff check checker tests skills/build/scripts`. Manifest: `claude plugin validate .`
- Trials: headless `claude -p` sessions on Sonnet in scratch repositories, with this checkout loaded by `--plugin-dir` and the installed `craft@craft` disabled through `--settings`. The commit message records each result before and after the change.
- Python 3.11 or later, standard library only, full type annotations. Tests: one behavior per test, a name that states the outcome, literal expected values.
- Skill text: short imperative sentences, one idea each. Phase files have at most 120 lines, briefs 60.
- Conventional Commits. The body says why. No path of a user's home folder and no name of a private product in any file: this repository is public.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| A fresh `opus` reviewer with the draft of the new brief read the approved plan of a finished run (23 tasks, about 10,600 words) with the code of that day. It took 7 minutes and $4.14 at list prices, and reported 24 findings: 8 blockers, 10 major, 6 minor. | One trial; the reviewer had no later code and no hint | 2026-12-25 |
| 8 of those findings match 8 of the 67 blocker and major findings that the run had later. The other 59 were not found. | Both lists compared by hand | 2026-12-25 |
| The fix rounds and re-reviews of that run took about 9.5 hours of agent time. | Timestamps in its transcripts | 2026-12-25 |
| `_session_part` starts the window of a run at its first dispatch whose block names the plan, whatever its role. A prompt without a block counts only when it starts inside the window. | Read in `transcripts.py` | 2026-12-25 |
| `claude/agents/reviewer.md` only says to follow the BRIEF, so the same agent can take another brief. | The trial used it | 2026-12-25 |

## Real-service checks

| Id | Do this, and expect this | After task | Needs | Who | Result |
|---|---|---|---|---|---|
| RC1 | In a scratch repository with an approved spec and a second path that writes the data, run `/craft:build plan` headless. Expect one plan review before the gate, and the second path in the plan (AC1, AC2). | 2 | nothing | craft | open |
| RC2 | In the small tier, write the combined file once with a `complex` task and once without. Expect a plan review only in the first (AC3). | 2 | nothing | craft | open |

## Tasks

### Task 1 — The run report leaves out a plan review  `[ ]`
- Goal: a plan review does not change the numbers of a run.
- Spec: R7, AC4, AC5
- Size: ~50 lines
- Files: modify `skills/build/scripts/run_report/dispatch.py`, `tests/run_report/test_dispatch.py`, `tests/run_report/test_transcripts.py`
- Design: `DispatchBlock.parse` returns `None` when the `ROLE` field is `plan-reviewer`. A comment says why: planning is not part of a run.
- Pattern: none needed
- Test cases:
  - unit: a block with `ROLE: plan-reviewer` and a `PLAN:` line is no dispatch block
  - integration: a session with a plan review, a pause and then a build has the window of the build alone, and only the build as its dispatch; when a session holds only a plan review and another one holds the build, only the second counts; a plan that only a plan review names has no numbers
  - interactions: none, the report only reads
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: none

### Task 2 — The plan is reviewed before its gate  `[ ]`
- Goal: craft dispatches the plan review, corrects the plan and reports the result at the gate.
- Spec: R1, R2, R3, R4, R5, R6, AC1, AC2, AC3
- Size: ~90 lines
- Files: create `skills/build/briefs/plan-reviewer.md`; modify `skills/build/phases/4-plan.md`, `skills/build/phases/small.md`, `checker/config.py`, `README.md`
- Design:
  - The brief is the text of the trial: what to read, the five checks (writers, facts, interactions, design, spec), the severities and the report format. It changes nothing and reads only.
  - `4-plan.md`, new step 7, after the commit of the draft: dispatch the reviewer with the block; check each finding against the code; correct the plan for each one that holds; measure what is marked `(unverified)`, as step 2 says; commit the corrections together. A finding under R3 becomes a question at the gate. A review that ends without a verdict is dispatched once more; when that one fails too, the gate says that the plan was not reviewed. The review runs once per plan.
  - The gate step also gives the number of findings, what they changed, and each finding left out with its reason.
  - The block has `ROLE: plan-reviewer`, `BRIEF`, `WORKDIR`, `REPOS` (only with several repositories), `SPEC` and `PLAN`. The model is the one that phase 5 gives the reviewer of a `complex` task.
  - `small.md`, step 3: when a task is `complex`, do step 7 of `4-plan.md` before the gate.
  - `checker/config.py`: the brief joins `REQUIRED_FILES`.
  - README: the flow diagram, and a short section on what the review does and what it cost in the trial.
- Pattern: none needed
- Test cases:
  - unit: the checker fails when the brief is required and missing, and passes once it exists; the line budgets and links hold
  - integration: RC1 and RC2, before and after the change
  - interactions: the user asks for a change at the gate after the review: the plan changes and no second review starts (read in the text, no trial)
- References: core.md, agents/agent-principles.md
- Complexity: complex. Depends on: 1
