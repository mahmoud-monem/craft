# Native mode and faster finishing

Date: 2026-12-28. Branch: feat/native-mode. Status: approved.

## Context

craft executes a plan task by task. In subagent mode, each task gets a new builder and a new reviewer, and each of them reads the plan and the references again. In inline mode the session builds, but only up to three tasks, and each one is still reviewed on its own.

Measurements of two large runs, 113 tasks:

- Fix rounds took 36% of the agent time, and one agent at a time was at work for 36 of 44 agent hours.
- After the branch review of one run, about nine more checks and fix rounds followed in three hours.
- The plan itself estimated 74 tasks above the limit of 300 lines, although its self-check forbids that without a reason. The real size was 17% above the estimate in the median. Tasks of up to 300 lines passed their first review in 14 of 27 cases, larger ones in 26 of 86.

A comparable feature was built by one session without a subagent per task, with a review per part of the plan. It took 12 active hours, against 30 for about the same number of lines. This is one run, so craft offers the mode and measures it.

## Goals and non-goals

G1 A long plan can be built by one session, with a fresh review of each part and of the whole branch.
G2 The time between the branch review and the pull request has a limit.
G3 No task above 300 estimated lines reaches the user without being named.
G4 The numbers of a native run can be compared with those of other runs.

Non-goals: parallel work on several parts, sending a fix back to the same builder, batches of similar edits, fewer gates before the plan, and a change of the plan review.

## Business rules

### Choice of the mode

R1 There are two modes: subagent-driven and native. Native replaces inline. At the mode question craft looks at the tasks of the plan, offers both, and marks one as recommended with a reason taken from this plan.
R2 craft recommends native when the tasks mostly build on each other or change the same files, and few are marked `complex`. It recommends subagents when most tasks are independent, or many are `complex`. A plan of up to three tasks is recommended as native, unless one of them is `complex`.
R3 The question says that native builds with the model of the session, and names that model when it is known. A model for the builder is offered only with the subagent mode.
R4 When the user has already named a mode, craft does not ask for it again.

### Parts

R5 A plan groups its tasks into parts. A part works on its own, holds at most eight tasks, belongs to one repository, and follows the order of the tasks. Each part says what works after it.
R6 A plan of up to three tasks has one part, unless it spans several repositories.
R7 A plan without parts, approved before this change, stays valid. When the user picks native for it, craft groups the open tasks into parts and commits that. This needs no approval.
R8 A task that phase 5 splits off (`Task 9b`) joins the part of its task. The part may then pass eight tasks.

### Native run

R9 When native is chosen, craft writes the mode and its start, with date, time and time zone, into the plan and commits it. A session that goes on with the plan in native mode adds its own start.
R10 The session builds the tasks in order and follows the loop and the rules of the builder brief, without its report and without its limit of 450 lines. Each task is one commit and one tick.
R11 After the last task of a part, the session runs the full test suite, the lint and the type check, and then sends the commits of the part to a fresh reviewer.
R12 The session fixes blocker and major findings itself, test first where behavior changes, and asks for a re-review of the fix commits. A part gets at most two fix rounds. After that craft stops and asks. With the standing answer on, the part gets one redesign first, as a task does today.
R13 Minor findings of a part wait for phase 6, as they do today.
R14 A plan with one part gets no part review. The branch review of phase 6 is its review.
R15 Real-service checks run after their task, as they do today.
R16 The state is in the plan and in git only. After the context was compacted, or in a new session, the session reads the rules of the native mode and the next open task again before it goes on. Part reviews are recorded in the plan, so that none is skipped or repeated.

### After the branch review

R17 All findings of the branch review that are worth fixing go into one fix round. One re-review of the fix commits follows when a blocker or a major finding was among them.
R18 When that re-review still reports a blocker or a major finding, open or new, craft stops and gives the user the findings with three options: one more round, accept them, or stop. This holds with the standing answer on.
R19 Minor findings of the re-review are reported and not fixed.
R20 A failed real-service check keeps its own rule: it may be fixed twice.

### Size limit

R21 Before the plan is committed for its review, craft lists every task whose estimate is above 300 lines with a command, not by reading. It splits each one, or keeps it whole with a reason.
R22 The message at the gate of the plan names each task that stays above 300 lines, with its reason, or says that there is none.
R23 The limit holds for every plan, because the mode is chosen after the plan is approved.

### Run report

R24 A native run lasts from its start in the plan to the end of its last subagent, or to its last tick when that is later.
R25 In a native run the tasks are counted by the ticks. Reviews, fix rounds and sizes are counted by part. In a run with one part the branch review counts as the review of that part.
R26 The report names the mode of the run: native, subagents, or both.
R27 Every report shows the added lines of the run in all, by the rules that count the size of a task.
R28 The numbers of a run in subagent mode do not change, apart from what R26 and R27 add.
R29 The history line holds the mode and the added lines. Lines of earlier versions stay readable.
R30 A number that cannot be determined is unknown, never zero.

## Acceptance criteria

AC1 For a plan of eight tasks that build on each other, the mode question offers both modes and recommends native. For a plan of eight independent tasks, five of them `complex`, it recommends subagents.
AC2 A new plan of ten tasks has a table of parts, each with at most eight tasks and with what works after it.
AC3 In a native run of a plan with two parts, no builder is dispatched, each task has its own commit and tick, one reviewer is dispatched after each part, and the branch review follows.
AC4 A native run of a plan with one part dispatches no reviewer before phase 6.
AC5 A new session that resumes a native run in the middle of a part goes on with the next open task, and reviews the whole part at its end.
AC6 A re-review of the branch fixes that reports a new major finding leads to a question with the three options and to no further fix, also with the standing answer on.
AC7 A plan with an estimate of 420 lines for one task does not reach its gate without a split or a named reason.
AC8 The report of a native run shows the mode, the tasks by their ticks, the reviews and fix rounds by part, and the added lines in all.
AC9 The report of a run in subagent mode shows the same hours, cost, tasks and sizes as before this change.
AC10 A run that has no start in the plan and no dispatch for it gives the reason why there are no numbers, as today.
AC11 A plan without parts, approved before this change, can be executed in both modes.

## Architecture

```
phase 4 --> plan file (parts, sizes, ticks, mode) <-- phase 5 --> native.md --> builder brief
                        ^                                 |                 \-> reviewer (part)
                        |                                 \--> builder, reviewer (task)
                   run report --> transcripts, git
```

- `phases/native.md` holds the rules of a native run. Only a native run reads it.
- Phase 5 keeps the choice of the mode, the task loop of the subagent mode, and what both modes share.
- The plan file is the only state that the phases and the run report share. The workflow text does not depend on the report.
- In the run report, calculation stays apart from reading. What the plan says about a run is read in one place and handed to the calculation.

## Contracts

The plan gets three additions:

- a section with the parts: name, tasks, what works after it, and the result of its review;
- the line with the mode and its start;
- nothing else changes, so a plan without them is still a plan.

The dispatch block of the reviewer gets a third scope, `part`, and may name several tasks.

The history line gets two fields: the mode and the added lines in all.

## Error handling

| Failure | Where it is handled | What the user sees |
|---|---|---|
| A part still fails after two fix rounds | Native mode | A question; with the standing answer on, one redesign first |
| A blocker or a major finding after the re-review of the branch | Phase 6 | A question with three options, always |
| A task above 300 lines | Phase 4 | A split, or its name and reason at the gate |
| A native run whose start cannot be read | Run report | The reason why there are no numbers, or unknown for the number concerned |
| A plan without parts in native mode | Native mode | A line that says how craft grouped the tasks |

## Test strategy

- Unit: the Python code of the run report, test first.
- Integration: the report on made-up transcripts, with a plan file in a real git repository. The numbers of the longest measured run are compared before and after.
- Trials with a headless model in scratch repositories, on the old and the new text: AC1 to AC7 and AC11. The results go into the commit messages. A rule whose problem does not show with the old text is reported to the user before it is dropped, because native mode itself is new and has no old text.
- Cannot be automated: whether a native run of a real feature is faster, and whether its code is as good. The next real run is measured with the report.

## Open questions

None.
