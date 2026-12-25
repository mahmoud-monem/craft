# Review the plan before it is approved

Date: 2026-12-25. Branch: feat/plan-review. Status: approved. Plan review: 2026-12-25, 15 findings.

## Context and goal

In phase 4 the author of the plan checks it, and the first independent look comes after the code of a task is written. In six measured runs with craft versions before #6, about half of the 110 blocker and major findings came from the plan: a path that writes the data, a fact about existing behavior or a combination of cases that it had missed. #6 made the plan ask for all three. Its author still checks the answers alone.

Goal: a fresh reviewer compares the plan with the code before the user is asked to approve it.

Not in this change: marking plan gaps in task reviews, and a question about one spec per deliverable. Both wait until a real run with #6 shows that they are needed.

## Rules and acceptance criteria

R1 After the plan is committed as a draft, and before its gate, one fresh reviewer compares it with the code.
R2 Craft checks each finding against the code, corrects the plan for those that hold, and commits the corrections. It never drops a finding silently.
R3 A finding that needs a change to the spec, or to an option the user chose, goes to the user as a question before craft asks for approval. The answer approves that change: craft writes it into the spec and the plan, and the gate of the spec does not repeat. When the user declines it, the spec stays as it is and the plan keeps the finding as left out, with the user's reason.
R4 The review runs once per plan. Neither the corrections nor a later change to the plan start another one.
R5 The full tier always has this review. The small tier has it when a task is marked `complex`. When the first `complex` task appears through a change at the gate, the review runs then, because none has run. In phase 5 no plan review starts: every task gets its own review there.
R6 The reviewer runs on the strongest Claude model that can be placed, normally `opus`.
R7 A plan review belongs to planning, so the run report leaves it out: it does not start a run, and its time and cost are not counted.
R8 The plan records the state of its review, each finding that craft left out with the reason, and each question that is still open. It does so before craft asks anything. A session that resumes a draft whose review is still open runs the review before the gate. A missing line counts as open in a plan, and in a combined file with a `complex` task.

AC1 In the full tier, the session dispatches the plan review after the commit of the draft and before it asks for approval (R1, R5).
AC2 When the review names a writer that the plan missed, the plan that the user is asked to approve covers it, and the message at the gate says so (R2).
AC3 In the small tier, a file with a `complex` task is reviewed, and a file without one is not (R5).
AC4 A session that holds a plan review and then a run reports the same numbers as the run alone (R7).
AC5 A session that holds only a plan review adds nothing to the run, and neither does the review of another plan inside the run (R7).
AC6 A new session that resumes a draft with `Plan review: open` runs the review before it asks for approval (R8).

## Design

```
phase 4    self-check → commit the draft → plan review → correct, record, commit → questions → gate
small tier the same, only when a task is `complex`

briefs/plan-reviewer.md            new      what the reviewer reads, checks and reports
phases/4-plan.md                   changed  steps 7 to 9, the dispatch block, the header line and the section "Plan review"
phases/small.md                    changed  step 3 and the header line
phases/multi-repo.md               changed  one review for all repositories, and a checkout that cannot be read
SKILL.md                           changed  resume of a draft whose review is open
scripts/run_report/dispatch.py     changed  DispatchBlock gets is_plan_review: bool = False
scripts/run_report/transcripts.py  changed  _session_part leaves out the dispatches of plan reviews
checker/config.py                  changed  requires the new brief
README.md                          changed  describes the review
```

No class is added.

- C1 A brief of its own, not a third scope of `reviewer.md`: it has no diff and no references to read, and it checks other things. The agent is the existing `reviewer`, which only follows its brief, so the always-on files stay as they are.
- C2 The dispatch block says `ROLE: plan-reviewer`. `parse` sets `is_plan_review` and keeps the role `OTHER`. `_session_part` drops these files before anything else looks at them. `None` from `parse` is not enough: a prompt without a plan counts as `other` when it starts inside a run. A new `Role` is not wanted: the history file writes one entry per role, so every line would get an empty one.
- C3 No second review of the corrections. The user reads the plan next, and every task still gets its own review.
- C4 With several repositories there is one plan review. `WORKDIR` is the home, and a `REPOS` line names the other checkouts, as in a branch review. The reviewer reads the rule files of every checkout, and the paths of a task belong to its `Repo`. A checkout it cannot read is a blocker finding: craft gets access and dispatches the review again, or records it as failed when the user gives no access.
- C5 The state is one line in the header of the plan: `Plan review: open`, `<date>, <n> findings`, `none` (small tier without a `complex` task) or `failed, <reason>`. State lives in files, as for the status.
- C6 The model is `opus` without a question. Only when a variable maps `opus` to another model, or forces one model on every subagent, craft follows the paragraph "Models" of phase 5.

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
| RC1 | In a scratch repository, commit a draft plan with `Plan review: open` that misses a second path which writes the data. Resume with `/craft:build plan` headless. Expect one plan review before the gate, a commit that adds the second path, and a gate message that names the finding (AC2, AC6). | 2 | nothing | craft | passed, 2026-12-25 |
| RC3 | In a scratch repository with an approved spec and no plan, run `/craft:build plan` headless. Expect the commit of the draft, then the plan review, then the question for approval (AC1). | 2 | nothing | craft | passed, 2026-12-25 |
| RC2 | In the small tier, write the combined file once with a `complex` task and once without. Expect a plan review only in the first (AC3). | 2 | nothing | craft | passed, 2026-12-25 |

## Decisions taken

Standing answer: on, 2026-12-25

| Id | Task | Question | Choice and reason | Other options |
|---|---|---|---|---|
| D1 | 2 | When does craft write the result of the review into the plan, when a finding needs an answer of the user? | Before it asks. In the first trial of RC1 the session asked first, and the file still said `Plan review: open`. A session that ends there loses the findings and pays for the review again (R4, R8). The question stays in the section "Plan review" until it is answered, and step 9 asks it, also in a later session | Ask first and record afterwards, as the plan said; keep a second file for the findings |
| D2 | 2 | What does craft do with a draft that has no `Plan review` line, such as one of an earlier version? | It counts as open, so the review runs. R5 says that the full tier always has it, and nothing would tell the user that it was skipped | Go to the gate and say that the plan was not reviewed |
| D3 | 2 | What happens to a question of the review when the user declines the change? | It becomes a finding that was left out, with the user's reason. R2 says that no finding is dropped silently, and the next reader sees why the plan differs from the review | Take the question out without a trace |

## Tasks

### Task 1 — The run report leaves out a plan review  `[x]`
- Goal: a plan review does not change the numbers of a run.
- Spec: R7, AC4, AC5
- Size: ~90 lines
- Files: modify `skills/build/scripts/run_report/dispatch.py`, `skills/build/scripts/run_report/transcripts.py`, `tests/run_report/test_dispatch.py`, `tests/run_report/test_transcripts.py`, and `tests/run_report/session_files.py` when its helper cannot write another role
- Design: as C2. `_session_part` leaves these files out of `blocks`, so they reach neither `naming`, nor the shape check, nor `without_plan`.
- Pattern: none needed
- Test cases:
  - unit: `ROLE: plan-reviewer` gives `is_plan_review`; every other role does not
  - integration: a plan review, a pause and then a build have the window and the dispatches of the build alone; a session with only a plan review adds nothing next to a session with a build; a plan that only a plan review names has no numbers; the review of another plan that starts inside a run is not counted; a record of an unknown shape in a plan review does not stop the report
  - interactions: none, the report only reads
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: none

### Task 2 — The plan is reviewed before its gate  `[x]`
- Goal: craft has the plan reviewed, corrects it and reports the result at the gate.
- Spec: R1, R2, R3, R4, R5, R6, R8, AC1, AC2, AC3, AC6
- Size: ~170 lines
- Files: create `skills/build/briefs/plan-reviewer.md`; modify `skills/build/SKILL.md`, `skills/build/phases/4-plan.md`, `skills/build/phases/small.md`, `skills/build/phases/multi-repo.md`, `checker/config.py`, `tests/checker/test_integration.py`, `README.md`
- Design:
  - `4-plan.md`: step 7 commits the draft with `Plan review: open`, step 8 is the review, step 9 asks its open questions and is the gate. The text of both steps and the block are under Code. The template gets the header line and the section "Plan review" (`<each finding left out, with the reason, and each open question; or "nothing left out">`).
  - `small.md`: the header line in the template. In step 3, after the commit: when a task is `complex`, do step 8 of `4-plan.md`. The rule of R5 for a first `complex` task at the gate. When a correction adds a fourth task, the existing rule holds: propose the full tier.
  - `SKILL.md`, resume list: a draft whose header says `Plan review: open` gets the review first, then its gate.
  - `checker/config.py`: the brief joins `REQUIRED_FILES`. The test for a missing phase file takes a path, so that it also covers this brief.
  - README: the flow diagram; a short section on the review; "a run lasts from its first subagent" becomes true again by leaving out the plan review; the paragraph on models names the plan review.
- Pattern: none needed
- Test cases:
  - unit: the checker reports the missing brief; line budgets, links and paths hold
  - integration: RC1, RC2 and RC3, before and after the change
  - interactions: a change at the gate after the review starts no second review; a first `complex` task at the gate starts one (both read in the text, no trial)
- References: core.md, agents/agent-principles.md
- Complexity: complex. Depends on: 1
- Code:

Steps 8 and 9 of `4-plan.md`:

```
8. Have the plan reviewed, once, before the user reads it: dispatch the plan reviewer as the section "Plan review" below says. Then:
   - Check each finding against the code yourself. Measure what is marked `(unverified)`, as step 2 says.
   - Correct the plan for each finding that holds. One that needs a change to the spec, or to an option the user chose, is a question instead.
   - Write `Plan review: <date>, <n> findings` into the header. Write each finding you left out, with your reason, and each open question into the section "Plan review". Commit all of it together, before you ask anything.
   A later change to the plan starts no new review.
9. Ask each open question of the section "Plan review" first. The answer approves that change: write it into the spec and the plan, take the question out, and commit. The gate of the spec does not repeat. When the user declines it, the spec stays as it is: write the question as a finding you left out, with the user's reason, and commit. Then give the user the path, a short summary, how many findings the review had and what they changed, and each finding you left out. Ask them to read the plan and approve. **Gate.**
```

The section "Plan review" of `4-plan.md`:

````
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
````

The brief `plan-reviewer.md`:

````
# Plan reviewer brief

You are a reviewer with no knowledge of how the plan was written. No code of it exists yet. Find what will make its tasks fail their first review. Change nothing. Run only commands that read.

## Read

1. The whole SPEC and the whole PLAN. They can be one file.
2. The rule files of the repository in WORKDIR, and of every checkout in REPOS.
3. The code that each task changes, and the code that calls it, writes the same data, or draws the result. With several repositories, the paths of a task belong to its `Repo`. Judge the plan by the code, never by what the plan says about the code.

## Check, for each task

- **Writers.** Search the code for every path that writes the data the task stores or derives. Name each path that the task neither covers nor leaves out with a reason.
- **Facts.** Take each statement about existing behavior: what another program draws or stores, a default, a library, what applies when nothing was saved. Compare it with the code. Name each one that is wrong, and each one that the design relies on and nobody has checked.
- **Interactions.** Two changes in one request, their order, a value already saved, a value never set, the same request twice. Name each case that can happen and that the plan leaves open.
- **Design.** The files, classes and signatures it names exist, or an earlier task creates them. No two tasks and no two rules contradict each other. A builder with no other context can do the task.
- **Spec.** Each goal, rule and acceptance criterion maps to a task whose design meets it.

## Findings

Report only what you can point to in the plan and in the code. Severity:

- `blocker`: the task as written gives wrong behavior or misses a requirement, or you cannot read a checkout.
- `major`: a builder would have to guess.
- `minor`: everything else worth fixing.

When you are not sure, write `(unverified)` and say what would confirm it.

## Report

One line per finding, most severe first, then the verdict. Nothing else. Write each path relative to its repository root.

```
<plan>:<line> — blocker|major|minor — Task <id>, <spec item>: <what the plan misses or gets wrong, with file:line of the code that shows it> — <the change to the plan>
VERDICT: approve | changes-required
```

The verdict is `changes-required` when any blocker or major finding exists.
````

## Plan review

All 15 findings of 2026-12-25 hold and are corrected above (2 blockers, 8 major, 5 minor). One was solved in another way than the reviewer proposed: a flag on the dispatch block instead of a new `Role`, with the reason in C2.
