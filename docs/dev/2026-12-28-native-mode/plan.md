# Plan: Native mode and faster finishing

Spec: [spec.md](spec.md). Status: draft. Plan review: open.

## Commands

- `uv run pytest -q`
- `uv run python -m checker .`
- `uv run python -m checker.version_raise origin/main` (after the commit)
- `uvx ruff check checker tests skills/build/scripts`
- `claude plugin validate .`

## Conventions

- [CONTRIBUTING.md](../../../CONTRIBUTING.md): a changed rule is tried on the old and the new text in a scratch repository, and both results go into the commit message. No private name, no home path and no transcript text goes into the repository.
- Line budgets, in `checker/config.py`: a phase file 120 lines, a brief 60. Shorten a text before raising a budget.
- The run report uses the standard library of Python 3.11 only, frozen dataclasses, a calculation without IO, and unknown instead of zero.
- Test files are in `tests/run_report/`, one per module, with the helpers `builders.py`, `session_files.py` and `repositories.py`.
- Text of a rule gets no test of its wording (TEST-23). Its test is the trial.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| The plans of two real runs estimated 79 of 119 tasks above 300 lines, and the pattern of C6 finds them all | `grep` over the `Size` lines of both plans; all 119 lines match the form `- Size: ~<n>` | 2026-12-28 |
| A text that a session writes with a tool stands in that session's own transcript, with a time, and first in a record that is neither `user` nor `assistant` | A line written into a plan today, searched in all transcripts | 2026-12-28 |
| No environment variable names the model of the session | `printenv` in a running session | 2026-12-28 |
| `5-execute.md` has 109 of 120 lines, `6-finish.md` 57, `4-plan.md` 117, `small.md` 81, `multi-repo.md` 73, `standing-answer.md` 55, `reviewer.md` 51 of 60 | `wc -l` | 2026-12-28 |
| The branch reviewer's `DIFF` ends in `HEAD`, for which `GitCheckout.added_lines` returns `None` | Reading `6-finish.md` and `git_checkout.py` | 2026-12-28 |

## Real-service checks

None. The trials of tasks 6 to 8 call a real model and are part of those tasks. A native run of a real feature is the user's next run, not a check of this branch.

## Code-level decisions

C1 The report finds the session of a native run by the start time in the plan (user's choice). The line is `Mode: native since <time>`, in UTC, as `date -u +%Y-%m-%dT%H:%M:%SZ` prints it. The session takes the time in one command and writes the line in the next, so that the transcript holds the text.
C2 The dispatch block of a part review has the line `PART: <number>` (user's choice), `SCOPE: part`, and all task ids of the part in `TASK`.
C3 `plan_file.py` reads what the plan says about a run. `run_numbers.py` stays free of IO.
C4 `DispatchBlock.unit` names what a review covers: the part, otherwise the task. Reviews, fix rounds and sizes are counted by unit, so a run in subagent mode keeps its numbers.
C5 Sections of the plan: `## Parts` with the columns Part, Tasks, What works after it, Review; and the mode lines directly below that table. `Review` holds `open`, `approved, <date>`, or `none` for the only part.
C6 The size check is one command: `grep -nE '^- Size: *~?(30[1-9]|3[1-9][0-9]|[4-9][0-9]{2}|[0-9]{4,})' <plan>`.
C7 Phase 6 gives the branch reviewer two commit hashes, not `HEAD`, so that the size of a run with one part can be counted.
C8 In a run with one part, the size leaves out the folder of the plan, because the branch range also holds the spec and the plan.
C9 Pattern: none needed anywhere.

## Class diagram

```
cli.main (changed)
  |-- uses --> PlanFile (new, plan_file.py)
  |              PlanFile.of(path) -> PlanFile
  |              native_starts: tuple[datetime, ...]
  |              ticked_tasks: frozenset[str]
  |-- uses --> GitCheckout (changed)
  |              tick_times(plan) -> tuple[datetime, ...]                (new)
  |              added_lines(commit_range, without=None) -> int | None   (changed)
  |-- uses --> TranscriptStore (changed)
  |              run_of(plan, native_starts=(), tick_times=()) -> Run
  |-- uses --> measure(run, asleep, added_lines, ticked_tasks=frozenset()) -> RunNumbers (changed)
  \-- uses --> render, HistoryFile (changed)

run.py            Mode (new enum): SUBAGENTS | NATIVE | BOTH;  Run + mode: Mode
dispatch.py       DispatchBlock + part: str | None, + unit: str | None (property)
run_numbers.py    RunNumbers + mode: Mode;  Tasks + parts: int | None;  Sizes + total: int | None
```

## Tasks

### Task 1 — Read what the plan says about a run  `[ ]`
- Goal: the starts and the ticks of a run can be read from its plan.
- Spec: R9, R25, R30
- Size: ~130 lines
- Files: create `skills/build/scripts/run_report/plan_file.py`, `tests/run_report/test_plan_file.py`
- Design: `@dataclass(frozen=True) class PlanFile` with `native_starts` in the order of the file and `ticked_tasks`; `PlanFile.of(path: Path) -> PlanFile`. A heading `### Task <id>` that ends in `` `[x]` `` is ticked. A file that cannot be read gives `NumbersNotAvailable`; so does a mode line whose time cannot be read, with the line in the reason.
- Pattern: none needed
- Test cases:
  - unit: no mode line; one; two; a time without a zone; a line that says `native` without a time; ticked and unticked tasks; an id with a letter (`9b`); a mode line or a heading inside a fenced code block, which does not count
  - integration: a plan file in `tmp_path`; a file that does not exist
  - interactions: none, because it only reads
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: none

### Task 2 — Count reviews by part  `[ ]`
- Goal: a review of a part counts like a review of a task.
- Spec: R25, R28, AC9
- Size: ~160 lines
- Files: modify `dispatch.py`, `run_numbers.py`, `cli.py` in `skills/build/scripts/run_report/`; modify `tests/run_report/builders.py`, `test_dispatch.py`, `test_run_numbers.py`
- Design: `PART` joins the field line pattern. `DispatchBlock.part: str | None = None`; `unit` returns `f"part {part}"` when there is a part, else `task`. `first_reviews`, `_tasks`, `_review_of` and `cli._added_lines_by_task` use `unit`.
- Pattern: none needed
- Test cases:
  - unit: a block with `PART` and three tasks; a block without it; `PART` inside the findings, which does not count; a part with a first review and a re-review; two reviewers for one part over the same range; parts and tasks in one run; a run without parts, whose numbers stay the same
  - integration: none new
  - interactions: a part and a task with the same number are kept apart
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: none

### Task 3 — Find the sessions of a native run  `[ ]`
- Goal: the building time and the cost of a native run belong to the run.
- Spec: R24, R26, R30, AC10
- Size: ~290 lines
- Files: modify `run.py`, `transcripts.py`, `git_checkout.py`; modify `tests/run_report/builders.py`, `session_files.py`, `test_transcripts.py`, `test_git_checkout.py`
- Design: `Mode` in `run.py`, and `Run.mode`. `TranscriptStore.run_of(plan, native_starts=(), tick_times=())`. A start belongs to the session whose main transcript holds its text in the record with the earliest time. The window of that session begins at the start, or at its first dispatch when that is earlier. It ends at the end of its last dispatch for the plan, or at the last tick before the next start, whichever is later. `mode` is `NATIVE` with a start and no builder dispatch, `BOTH` with both, else `SUBAGENTS`. `GitCheckout.tick_times(plan)` gives the commit times of the commits that change a ticked heading, by `git log -G`.
- Pattern: none needed
- Test cases:
  - unit: none; the module reads files
  - integration: a native session with two part reviews; one without any dispatch; two sessions, one start each; a start whose text a later session only reads; a start that no transcript holds, which gives a reason; a subagent run, whose windows stay the same; a run that changed its mode; the wait for a user inside a native window; `tick_times` with no tick, with two, and outside a repository
  - interactions: a tick after the last review; a second start before the first session's last tick
- References: core.md, testing.md, stacks/python.md
- Complexity: complex. Depends on: Task 1, Task 2

### Task 4 — Numbers of a native run  `[ ]`
- Goal: the calculation knows the mode, the ticked tasks, the parts and the lines in all.
- Spec: R25, R26, R27, R28, R30, AC8, AC9
- Size: ~270 lines
- Files: modify `run_numbers.py`, `summary.py`; modify `test_run_numbers.py`, `test_summary.py`
- Design: `measure(run, asleep, added_lines, ticked_tasks=frozenset())`. In `SUBAGENTS` mode tasks are counted as today and `Tasks.parts` is `None`. Otherwise `count` is the number of ticked tasks and `parts` the number of units with a review. With no unit in a native run, the branch reviews are the reviews of one part: the earliest is the first review, and each later range with a verdict is a fix round. `Sizes.total` is the sum of the known sizes, `None` when one is missing or none is known. The first line of the report ends in the mode; the line of the tasks reads `Tasks: 18 in 3 parts; 2 parts passed their first review; 1 fix round`; the line of the size starts with the total.
- Pattern: none needed
- Test cases:
  - unit: each mode; one part, two parts, no review yet; the branch review as the review of the only part, with and without a re-review; a branch review that is not the only part, which does not count; a total with a missing size; no ticked task; each new line of the report, with one and with several parts
  - integration: none
  - interactions: a run with builders and a native start
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: Task 2, Task 3

### Task 5 — Connect the report and the history  `[ ]`
- Goal: the command prints and records the numbers of a native run.
- Spec: R24, R29, R30, AC8, AC9, AC10
- Size: ~230 lines
- Files: modify `cli.py`, `history.py`, `git_checkout.py`; modify `test_command_line.py`, `test_history.py`, `test_git_checkout.py`
- Writers: `HistoryFile.record` is the only writer of `craft/runs.jsonl` (searched with `git grep runs.jsonl`)
- Design: `main` reads the `PlanFile` first, then the tick times, then the run. `added_lines(commit_range, without: Path | None = None)` leaves out a folder by a pathspec; `cli` passes the folder of the plan for the only part. The history entry gets `mode`, and `sizes` its `total` by `asdict`. The rule that keeps known sizes stays as it is.
- Pattern: none needed
- Test cases:
  - unit: none
  - integration: the command on a native run in a real git repository, with one part and with two; the same subagent run as before, with the mode and the total added; an unreadable mode line, which exits with 1 and its reason; a history with a line of the earlier version, which stays; a line of the same run without `mode`, which is replaced; `without` for a folder that is in the range and one that is not
  - interactions: the same run recorded twice
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: Task 1, Task 3, Task 4

### Task 6 — Parts and a size limit that holds  `[ ]`
- Goal: a plan is grouped into parts, and no task above the limit passes unnamed.
- Spec: R5, R6, R21, R22, R23, AC2, AC7
- Size: ~40 lines
- Files: modify `skills/build/phases/4-plan.md`, `skills/build/phases/small.md`
- Design: step 6 of phase 4 runs the command of C6 on the plan and splits each task it prints, or writes the reason behind its size. Step 9 names each task that stays above, or says there is none. The template gets `## Parts` before the tasks (C5), and the rules say what a part is. The combined file of the small tier gets the table and the check too. `4-plan.md` has 3 lines left, so other text there is shortened, with its meaning kept.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: trials, old text against new. A planner gets a spec whose tasks are large (AC7); a planner gets a spec for about ten tasks (AC2)
  - interactions: a task that is kept whole with a reason is named at the gate
- References: core.md, clean-code.md
- Complexity: normal. Depends on: none

### Task 7 — Native mode  `[ ]`
- Goal: one session builds a plan part by part, with a fresh review of each part.
- Spec: R1 to R4, R7 to R16, AC1, AC3, AC4, AC5, AC11
- Size: ~130 lines
- Files: create `skills/build/phases/native.md`; modify `skills/build/phases/5-execute.md`, `skills/build/briefs/reviewer.md`, `skills/build/briefs/builder.md`, `skills/build/phases/small.md`
- Design: section 1 of phase 5 offers both modes and holds the criteria of R2; every word about inline goes. `native.md` holds: the start line (C1), grouping an old plan, the loop of a task, the end of a part, the fix rounds, and what to read again after a compaction. The dispatch block of a part review stands in `native.md` (C2). The reviewer brief gets the scope `part`: the checks of the task scope for every task of the part, and logic duplicated between them. A part is reviewed by the model for `complex` tasks when it holds one.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: trials with a headless model. The mode question for a dependent and for an independent plan, old text against new (AC1); a native run with two parts of two small tasks (AC3); one with a single part (AC4); a session that resumes in the middle of a part (AC5); a plan without parts (AC11)
  - interactions: a part review that finds a fault, and the next part after its fix
- References: core.md, clean-code.md
- Complexity: complex. Depends on: Task 6

### Task 8 — A limit after the branch review  `[ ]`
- Goal: the finish phase ends after one fix round, or asks.
- Spec: R12, R17, R18, R19, R20, AC6
- Size: ~40 lines
- Files: modify `skills/build/phases/6-finish.md`, `skills/build/phases/standing-answer.md`, `skills/build/phases/multi-repo.md`
- Design: steps 5 and 6 of phase 6 state the one round, the one re-review and the stop with its three options. Its dispatch block takes two hashes (C7). The standing answer lists the stop under "Still ask", and lets a part have the one redesign of a task. The rules for several repositories name parts, the native mode and the limit per repository.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: a trial of a finish phase whose re-review reports a new major finding, with the standing answer on, old text against new (AC6)
  - interactions: a failed real-service check after the limit is used up, which keeps its own two fixes
- References: core.md, git-github.md
- Complexity: normal. Depends on: Task 7

### Task 9 — Say what changed  `[ ]`
- Goal: a user finds the two modes, the parts, the limits and the new numbers.
- Spec: G1 to G4
- Size: ~60 lines
- Files: modify `README.md`, `docs/ARCHITECTURE.md`, `CHANGELOG.md`, `.claude-plugin/plugin.json` (1.7.0)
- Design: README: the modes with when to pick which, the run numbers, and that the history line holds the mode. ARCHITECTURE: the loop of both modes, the new module, the state in the plan. No text says inline any more.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: the checks of the repository, and `git grep -i inline` over the plugin's own rules
  - interactions: none
- References: core.md, git-github.md
- Complexity: normal. Depends on: Task 5, Task 8

## Coverage

| Spec item | Task |
|---|---|
| G1, R1 to R4, R7 to R16, AC1, AC3, AC4, AC5, AC11 | 7 (R12 also 8) |
| R5, R6, G3, R21 to R23, AC2, AC7 | 6 |
| G2, R17 to R20, AC6 | 8 |
| G4, R24, AC10 | 3, 5 |
| R25, R26, R27, AC8 | 2, 3, 4 |
| R28, AC9 | 2, 4, 5 |
| R29 | 5 |
| R30 | 1, 3, 4, 5 |

## Plan review
