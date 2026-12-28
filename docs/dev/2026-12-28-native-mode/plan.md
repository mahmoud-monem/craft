# Plan: Native mode and faster finishing

Spec: [spec.md](spec.md). Status: approved. Plan review: 2026-12-28, 22 findings.

## Commands

- `uv run pytest -q`
- `uv run python -m checker .`
- `uv run python -m checker.version_raise origin/main` (from Task 9 on, which raises the version)
- `uvx ruff check checker tests skills/build/scripts`
- `claude plugin validate .`

## Conventions

- [CONTRIBUTING.md](../../../CONTRIBUTING.md): a changed rule is tried on the old and the new text in a scratch repository, and both results go into the commit message. No private name, no home path and no transcript text goes into the repository.
- Line budgets, in `checker/config.py`: a phase file 120 lines, a brief 60. Shorten a text before raising a budget.
- The run report uses the standard library of Python 3.11 only, frozen dataclasses, a calculation without IO, and unknown instead of zero.
- Test files are in `tests/run_report/`, one per module, with the helpers `builders.py`, `session_files.py` and `repositories.py`.
- Text of a rule gets no test of its wording (TEST-23). Its test is the trial:
  - The old text is `git archive <commit before the task>`, unpacked into a scratch folder outside the repository. The new text is this checkout.
  - One run: `claude -p "<request>" --model sonnet --setting-sources project --plugin-dir <old or new text> --allowedTools "Read,Write,Edit,Bash,Grep,Glob,Skill,Agent" --output-format stream-json --verbose < /dev/null > <file>`, started inside a copy of a small scratch repository. The prompt comes before `--allowedTools`. The output shows every tool call.
  - Start the runs of one trial at the same time, each in its own copy, and limit each one to about 5 minutes. Two runs per text are enough to begin with; add runs when the results differ.
  - A headless run cannot answer a question. A request names the tier, the approvals and the answers it needs, or the trial ends at the question and judges its text.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| The plans of two real runs estimated 79 of 119 tasks above 300 lines, and the command of C6 finds them all, with their headings | The command on both plans; all 119 lines match the form `- Size: ~<n>` | 2026-12-28 |
| A text that a session writes with a tool stands in that session's own transcript, with a time, with a time. The first record that holds it is of the type `assistant` or `call-started` | Three texts written into plans today, searched in all transcripts | 2026-12-28 |
| No environment variable names the model of the session | `printenv` in a running session | 2026-12-28 |
| `5-execute.md` has 109 of 120 lines, `6-finish.md` 57, `4-plan.md` 117, `small.md` 81, `multi-repo.md` 73, `standing-answer.md` 55, `reviewer.md` 51 of 60 | `wc -l` | 2026-12-28 |
| After a squash merge, `git log -G` finds only the squash commit for the ticked headings, with the time of the merge | A scratch repository | 2026-12-28 |
| A copy of a session (a fork, or a session that was resumed as a new one) keeps the times of the records it shares. In all 3 pairs among 340 sessions, only one copy went on after the split | A script over all transcripts, by the ids of the replies | 2026-12-28 |
| The branch reviewer's `DIFF` ends in `HEAD`, for which `GitCheckout.added_lines` returns `None` | Reading `6-finish.md` and `git_checkout.py` | 2026-12-28 |

## Real-service checks

None. The trials of tasks 6 to 8 call a real model and are part of those tasks. A native run of a real feature is the user's next run, not a check of this branch.

## Code-level decisions

C1 The report finds the session of a native run by the start time in the plan (user's choice). The line is `Mode: native since <time>`, in UTC, as `date -u +%Y-%m-%dT%H:%M:%SZ` prints it. The session takes the time in one command and writes the line in the next, so that the transcript holds the text.
C2 The dispatch block of a part review has the line `PART: <number>` (user's choice), `SCOPE: part`, and all task ids of the part in `TASK`.
C3 `plan_file.py` reads what the plan says about a run. `run_numbers.py` stays free of IO.
C4 `DispatchBlock.unit` names what a review covers: `part <number>`, otherwise the task. Reviews, fix rounds and sizes are counted by unit, so a run in subagent mode keeps its numbers. `reviews_by_unit(run: Run) -> dict[str, Dispatch | None]` replaces `first_reviews`. In a `NATIVE` run without a part review it returns the earliest branch review as the review of part 1.
C5 Sections of the plan: `## Parts` with the columns Part, Tasks, What works after it, Review; and the mode lines directly below that table. `Review` holds `open`; `changes-required, round <n>`; `approved, <date>`; or `none` for the only part. Each change of the cell is a commit of the plan. Its body lists the open findings after a `changes-required`, and the minor findings after an approval. Phase 6 already reads the minor findings from the commits of the plan file.
C6 The size check is one command that prints the heading and the size of each task above 300: `awk '/^### Task/{t=$0} /^- Size:/{n=$0; gsub(/,/,"",n); match(n,/[0-9]+/); if (substr(n,RSTART,RLENGTH)+0>300) print t " | " $0}' <plan>`.
C7 Phase 6 gives the branch reviewer two commit hashes, not `HEAD`, so that the size of a run with one part can be counted.
C8 The size of a part leaves out the plan file and the `spec.md` beside it when they are in the checkout of the review, because the range also holds ticks, the spec and the plan. Other files of that folder count. The size of a task stays as it is. Known limit: outside subagent mode the total is unknown only when a review has no size. Ticked tasks that no review covers are not in it and do not make it unknown, such as those of a last part that has no review yet, or of a plan with one part that changed from subagents to native.
C9 The window of a native session begins at its start in the plan, or at its first dispatch when that is earlier. It ends at the latest of these: the end of its last dispatch for the plan, and its last tick. A tick belongs to it when it lies between the start and the first of these: the next start, the first dispatch of another session of the run, the last record of the session. Ticks have the author's date, which a rebase keeps. When several sessions hold the start at the same earliest time, they are copies, and the start belongs to the one whose last reply is the latest. The others get no window from it, and their waits do not count. Of the waits of a session with a native start, only the part inside its window counts. Known limit, accepted by the user: when both copies of a session go on, each with a start of its own, and share a dispatch from before the split, waits from before the later start count too, and hide working time of the other copy. A start without a dispatch and without a tick has no window; when the run has no window at all, the report gives the reason.
A run without a native start and without a builder has no known mode (D5).
C10 The mode question is asked again in a new session, also when the plan has a mode line, and then recommends the mode of that line. When the request names the mode, the question leaves the mode out and still covers the reviewer's model, missing keys and the standing answer. After a compaction in the same session nothing is asked.
C11 A change to subagents is written into the plan as `Mode: subagents since <time>`, below the native lines (D4). A change of the mode inside a part: before a change to subagents, the tasks built so far get the review of the part. After a change to native, the part review covers only the tasks that the session builds, and a part without such tasks gets `none`. Unticked tasks of an approved part move into a new part (D3).
C12 The `DIFF` of a part is `<hash before its first task built in native mode>..<hash of its last commit>`, found with `git log`, never `HEAD`. A re-review covers the fix commits only.
C13 Pattern: none needed anywhere.

## Class diagram

```
cli.main (changed)
  |-- uses --> PlanFile (new, plan_file.py)
  |              PlanFile.of(path) -> PlanFile
  |              native_starts: tuple[datetime, ...]
  |              ticked_tasks: frozenset[str]
  |-- uses --> GitCheckout (changed)
  |              tick_times(plan) -> tuple[datetime, ...]                (new; author dates)
  |              added_lines(commit_range, without=None) -> int | None   (changed)
  |-- uses --> TranscriptStore (changed)
  |              run_of(plan, native_starts=(), tick_times=()) -> Run
  |-- uses --> measure(run, asleep, added_lines, ticked_tasks=frozenset()) -> RunNumbers (changed)
  \-- uses --> render, HistoryFile (changed)

run.py            Mode (new enum): SUBAGENTS | NATIVE | BOTH;  Run + mode: Mode
dispatch.py       DispatchBlock + part: str | None, + unit: str | None (property)
run_numbers.py    RunNumbers + mode: Mode;  Tasks + reviewed: int, + parts: int | None;  Sizes + total: int | None
                  reviews_by_unit(run) (replaces first_reviews)
```

## Decisions taken
Standing answer: on, 2026-12-28

| Id | Task | Question | Choice and reason | Other options |
|---|---|---|---|---|
| D1 | 3 | Redesign: how does the report treat copies of a native session, after two fix rounds on merging them? | A start belongs to the copy with the latest reply, and nothing is merged. In every real pair only one copy went on, and that one holds the whole history. Two copies that both build at the same time lose the hours of one | Go on merging windows and waits of all copies, which needed a new rule in each round |
| D2 | 3 | The task still has one major finding after its redesign: the limit that C9 now names. | Accepted by the user on 2026-12-28. It changes only a number of the report, and none of the 3 real pairs of copies went that way | One more fix round; no numbers for any copied session |
| D3 | 7 | What happens to an approved part with unticked tasks when the run returns to native mode? | Those tasks move into a new part with the next free number. So one part has one first review and one range, for the reviewer and for the report | Open the approved part again, which gives one part two first reviews |
| D4 | 7 | How does a later session know that a native run went back to subagents? | By a line `Mode: subagents since <time>` in the plan, in the form of C1. The latest mode line says how the run went on last, and where native mode started again | Leave only the native lines, which look the same after a resume and after a return |
| D5 | 3 | Which mode does a run show that has no native start, no builder and reviews of single tasks? | None: the mode is unknown. Those are runs of the removed inline mode, and their other numbers stay as they are | Call them subagents, which is wrong; refuse the report, which takes away numbers that were there |

## Tasks

### Task 1 — Read what the plan says about a run  `[x]`
- Goal: the starts and the ticks of a run can be read from its plan and from git.
- Spec: R9, R25, R28, R30
- Size: ~190 lines
- Files: create `skills/build/scripts/run_report/plan_file.py`, `tests/run_report/test_plan_file.py`; modify `git_checkout.py`, `tests/run_report/test_git_checkout.py`
- Design: `@dataclass(frozen=True) class PlanFile` with `native_starts` in the order of the file and `ticked_tasks`; `PlanFile.of(path: Path) -> PlanFile`. A heading `### Task <id>` that ends in `` `[x]` `` is ticked. A file that cannot be read gives no starts and no ticks, because the report of a run in subagent mode needs only the path. A mode line whose time cannot be read gives `NumbersNotAvailable` with the line in the reason. `GitCheckout.tick_times(plan)` gives the author dates of the commits that change a ticked heading, by `git log -G`.
- Pattern: none needed
- Test cases:
  - unit: no mode line; one; two; a time without a zone; a line that says `native` without a time; ticked and unticked tasks; an id with a letter (`9b`); a mode line or a heading inside a fenced code block, which does not count
  - integration: a plan file in `tmp_path`; a file that does not exist; `tick_times` with no tick, with two, after a squash into one commit, and outside a repository
  - interactions: none, because it only reads
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: none

### Task 2 — Count reviews by part  `[x]`
- Goal: a review of a part counts like a review of a task.
- Spec: R25, R28, AC9
- Size: ~170 lines
- Files: modify `dispatch.py`, `run_numbers.py`, `cli.py` in `skills/build/scripts/run_report/`; modify `tests/run_report/builders.py`, `test_dispatch.py`, `test_run_numbers.py`
- Design: `PART` joins the field line pattern. `DispatchBlock.part: str | None = None`; `unit` returns `f"part {part}"` when there is a part, else `task`. `reviews_by_unit(run)` (C4, still without the only part) replaces `first_reviews`; `_tasks`, `_sizes`, `_review_of` and `cli` use it.
- Pattern: none needed
- Test cases:
  - unit: a block with `PART` and three tasks; a block without it; `PART` inside the findings, which does not count; a part with a first review and a re-review; two reviewers for one part over the same range; parts and tasks in one run; a run without parts, whose numbers stay the same
  - integration: none new
  - interactions: a part and a task with the same number are kept apart
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: none

### Task 3 — Find the sessions of a native run  `[x]`
- Goal: the building time and the cost of a native run belong to the run.
- Spec: R24, R26, R30, AC10
- Size: ~290 lines
- Files: modify `run.py`, `transcripts.py`; modify `tests/run_report/builders.py`, `session_files.py`, `test_transcripts.py`
- Design: `Mode` in `run.py`, and `Run.mode`. `TranscriptStore.run_of(plan, native_starts=(), tick_times=())`. A start belongs to the session whose main transcript holds its text in the record with the earliest time; among copies, to the one with the latest reply, that is the last record of the type `assistant` (D1). The code that merges the windows and the waits of copies goes. The window follows C9. `_session_part` no longer returns `None` for a session that a start belongs to, and `run_of` asks for a dispatch with a request only when no start belongs to a session; for a native session the shape of its main records is checked instead. `mode` is `NATIVE` with a start and no builder dispatch, `BOTH` with both, else `SUBAGENTS`.
- Pattern: none needed
- Test cases:
  - unit: none; the module reads files
  - integration: a native session with two part reviews; one without any dispatch; two sessions, one start each; a start whose text a later session only reads; a copy that stopped early, sorted before and after the original; a copy whose last record is late but whose last reply is not; a start that no transcript holds, which gives a reason; a start without a dispatch and without a tick, alone and beside another session; a subagent run, whose windows stay the same; native on one day and subagents in another session on the next, where the time between them is not counted; the wait for a user inside a native window
  - interactions: a tick after the last review; a second start before the first session's last tick; a tick later than the last record of the session, as after a squash merge
- References: core.md, testing.md, stacks/python.md
- Complexity: complex. Depends on: Task 1, Task 2

### Task 4 — Numbers of a native run  `[x]`
- Goal: the calculation knows the mode, the ticked tasks, the parts and the lines in all.
- Spec: R25, R26, R27, R28, R30, AC8, AC9
- Size: ~290 lines
- Files: modify `run_numbers.py`; modify `test_run_numbers.py`, `test_history.py`, `test_summary.py` (only where they build the numbers)
- Design: `measure(run, asleep, added_lines, ticked_tasks=frozenset())`. In `SUBAGENTS` mode tasks are counted as today and `Tasks.parts` is `None`. Otherwise `count` is the number of ticked tasks, `reviewed` the number of units with a review, and `parts` the number of those with a `PART`. `reviews_by_unit` gets the only part (C4); each later branch review of another range with a verdict is a fix round of it. `Sizes.total` is the sum of the known sizes, `None` when one is missing or none is known. `Sizes.above_cap` is `None` outside `SUBAGENTS` mode, because the limit is one for tasks.
- Pattern: none needed
- Test cases:
  - unit: each mode; one part, two parts, no review yet; the branch review as the review of the only part, with and without a re-review; a branch review that is not the only part, which does not count; a total with a missing size; no ticked task
  - integration: none
  - interactions: a run with builders and a native start
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: Task 2, Task 3

### Task 4b — The report's text for a native run  `[x]`
- Goal: the report says the mode, the parts and the added lines in all.
- Spec: R25, R26, R27, R28, AC8, AC9
- Size: ~175 lines
- Files: modify `summary.py`; modify `test_summary.py`, `test_command_line.py` (the expected output of the runs that are there)
- Design: The lines of the report:
  - `Run: <plan> (<repository>), <day> to <day>, native` (or `subagents`, or `both modes`)
  - native: `Tasks: 18; 3 parts reviewed, 2 passed their first review; 1 fix round`
  - both: `Tasks: 18; 2 parts and 6 tasks reviewed, 5 passed their first review; 1 fix round`
  - native and both: `Size: 12400 added lines in all; median 3100 per review; 1 review without a size`
  - subagents: `Size: 3100 added lines in all; median 58 added lines; 5 tasks above 300`
- Pattern: none needed
- Test cases:
  - unit: each new line of the report, with one and with several parts, in each mode, and with unknown values
  - integration: the expected output of the existing runs in subagent mode, with the mode and the total added
  - interactions: none
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: Task 4

### Task 5 — Connect the report and the history  `[x]`
- Goal: the command prints and records the numbers of a native run.
- Spec: R24, R29, R30, AC8, AC9, AC10
- Size: ~230 lines
- Files: modify `cli.py`, `history.py`, `git_checkout.py`; modify `test_command_line.py`, `test_history.py`, `test_git_checkout.py`
- Writers: `HistoryFile.record` is the only writer of `craft/runs.jsonl` (searched with `git grep runs.jsonl`)
- Design: `main` reads the `PlanFile` first, then the tick times, then the run. `added_lines(commit_range, without: Path | None = None)` leaves out a folder by a pathspec, and ignores one outside the checkout; `cli` passes the folder of the plan for each part (C8). The history entry gets `mode`, and `sizes` its `total` by `asdict`. When the sizes of an earlier line are kept and that line has no `total`, it is written as `null`.
- Pattern: none needed
- Test cases:
  - unit: none
  - integration: the command on a native run in a real git repository, with one part and with two; the same subagent run as before, with the mode and the total added; an unreadable mode line, which exits with 1 and its reason; a history with a line of the earlier version, which stays; a line of the same run without `mode`, which is replaced; kept sizes of an earlier version, whose total becomes `null`; a plan file that is gone, with the same numbers as before; `without` for a folder that is in the range and one that is not
  - interactions: the same run recorded twice
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: Task 1, Task 3, Task 4b

### Task 6 — Parts and a size limit that holds  `[x]`
- Goal: a plan is grouped into parts, and no task above the limit passes unnamed.
- Spec: R5, R6, R21, R22, R23, AC2, AC7
- Size: ~40 lines
- Files: modify `skills/build/phases/4-plan.md`, `skills/build/phases/small.md`
- Design: step 6 of phase 4 runs the command of C6 on the plan, and splits each task it prints, or writes the reason behind its size. Step 9 names each task that stays above, or says there is none. The template gets `## Parts` before the tasks (C5), and the rules say what a part is. The combined file of the small tier gets the table and the check too. `4-plan.md` has 3 lines left, so other text there is shortened, with its meaning kept.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: trials, old text against new. A planner gets a spec whose tasks are large (AC7); a planner gets a spec for about ten tasks (AC2)
  - interactions: a task that is kept whole with a reason is named at the gate
- References: core.md, clean-code.md
- Complexity: normal. Depends on: none

### Task 7 — Native mode  `[x]`
- Goal: one session builds a plan part by part, with a fresh review of each part.
- Spec: R1 to R4, R7 to R16, AC1, AC3, AC4, AC5, AC11
- Size: ~150 lines
- Files: create `skills/build/phases/native.md`; modify `skills/build/phases/5-execute.md`, `skills/build/SKILL.md`, `skills/build/briefs/reviewer.md`, `skills/build/phases/small.md`, `checker/config.py` (the new file in `REQUIRED_FILES`)
- Design: section 1 of phase 5 offers both modes, holds the criteria of R2 and asks as C10 says; every word about inline goes. A part review that is `open` or `changes-required` keeps the run in phase 5, also when every task is ticked: `SKILL.md` says so where it resumes, and phase 5 where it ends. The rule about a task that is larger than planned holds for subagents only, and adds the new task to the part of its task (R8). A native task is not split for its size. `native.md` holds: the start line (C1), grouping an old plan, the loop of a task, the end of a part with its `DIFF` (C12), the states of the review and where findings are kept (C5), the fix rounds, a change of the mode (C11), and what to read again after a compaction. The dispatch block of a part review stands in `native.md` (C2). The reviewer brief gets the scope `part`: the checks of the task scope for every task of the part, and logic duplicated between them. A part is reviewed by the model for `complex` tasks when it holds one.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: trials with a headless model. The mode question for a dependent and for an independent plan, old text against new (AC1); a native run with two parts of two small tasks (AC3); one with a single part (AC4); a session that resumes in the middle of a part, one that resumes after the last tick with the review still `open`, and one after a first `changes-required` (AC5; the request names the native mode); a plan without parts (AC11)
  - interactions: a part review that finds a fault, and the next part after its fix; a minor finding of a part review, which phase 6 has to find
- References: core.md, clean-code.md
- Complexity: complex. Depends on: Task 6

### Task 8 — A limit after the branch review  `[x]`
- Goal: the finish phase ends after one fix round, or asks.
- Spec: R12, R17, R18, R19, R20, AC6
- Size: ~40 lines
- Files: modify `skills/build/phases/6-finish.md`, `skills/build/phases/standing-answer.md`, `skills/build/phases/multi-repo.md`
- Design: steps 5 and 6 of phase 6 state the one round, the one re-review and the stop with its three options. Its dispatch block takes two hashes (C7). A blocker or a major finding in the re-review of a check's fix uses up the second fix of that check; after that craft stops with the three options. The standing answer lists the stop under "Still ask", and lets a part have the one redesign of a task. The rules for several repositories name parts, the native mode and the limit per repository.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: a trial of a finish phase whose re-review reports a new major finding, with the standing answer on, old text against new (AC6)
  - interactions: a failed real-service check after the limit is used up, which keeps its own two fixes
- References: core.md, git-github.md
- Complexity: normal. Depends on: Task 7

### Task 9 — Say what changed  `[x]`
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
| R25, R26, R27, AC8 | 1, 2, 3, 4, 4b |
| R28, AC9 | 2, 4, 4b, 5 |
| R29 | 5 |
| R30 | 1, 3, 4, 5 |

## Plan review

Every finding was corrected. One is corrected only in part: after a squash merge the ticks of the branch are gone, so a report made then has no time for a native session that ended without a dispatch. The final report of phase 6 is made before the merge, so its line in the history is right. No question is open.
