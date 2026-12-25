# Plan: Faster and more robust runs

Spec: docs/dev/2026-12-24-faster-runs/spec.md. Status: approved.

## Commands

- Tests: `uv run pytest -q`. One file: `uv run pytest -q tests/run_report/test_timeline.py`.
- Structure: `uv run python -m checker .`
- Lint: `uvx ruff check checker tests skills/build/scripts`
- Manifest: `claude plugin validate .`
- Trials: headless `claude -p` sessions on Sonnet in scratch repositories, with this checkout loaded by `--plugin-dir` and the installed `craft@craft` disabled for the session through `--settings`. Independent trials run at the same time, at most three at once. The commit message records the result of each trial before and after the change, by acceptance criterion.

## Conventions

- Python 3.11 or later, standard library only, full type annotations, frozen dataclasses for values, `pathlib` for paths. Follow `checker/`: small modules, private helpers with a leading underscore, no comments that repeat the code.
- Tests: pytest, one behavior per test, a name that states the outcome, blank lines between arrange, act and assert, literal expected values. Files on disk come from `tests/checker/tree.py` or `tmp_path`.
- Skill text: short imperative sentences, one idea each. Phase files have at most 120 lines, briefs 60, `SKILL.md` 120. Links stay inside `skills/build/`.
- Conventional Commits. The body says why. No path of a user's home folder and no name of a private product in any file.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| Every Agent call has a file `<session>/subagents/agent-*.jsonl` with a `.meta.json` beside it, which holds `agentType` and `toolUseId`. The first user record of the file is the dispatch block. | 32 of 32 calls of one run | 2026-12-24 |
| Several records of one message repeat the same `message.id` and the same `usage`. | 143 messages of one run | 2026-12-24 |
| A `system` record with subtype `turn_duration` ends each turn of the main session. It has `pendingBackgroundAgentCount` while subagents still run. A prompt typed by a person has `origin.kind` = `human`; a finished subagent has `task-notification`. | Six runs, versions 2.1.353 to 2.1.357 | 2026-12-24 |
| One session can hold two runs, and `gitBranch` can name another branch for hours. The `PLAN:` line was right in every dispatch. | Six runs | 2026-12-24 |
| The `TASK:` line reads `Task 9` in 308 dispatches with a `PLAN:` line and `9` in 37. Four name several tasks, 8 hold other text and 39 have no such line. | All dispatches with a `PLAN:` line, each file name once | 2026-12-24 |
| The last `VERDICT:` line was `approve` or `changes-required` in 168 of 169 reviews. The other one had none, because the dispatch failed. | All reviews | 2026-12-24 |
| In the output of `pmset -g log`, a line of kind `Sleep` starts sleep, and the next line of kind `Wake` ends it. Other kinds stand between them. The log went back 8 days. | The log of the owner's Mac | 2026-12-24 |
| A session writes user records that are not the user's: a compaction summary (`isCompactSummary`), local commands and `isMeta` records. In 16 gaps, 145 hours in all, one of them stood between the end of a turn and the next prompt. | All sessions | 2026-12-25 |
| A line of kind `Start`, "powerd process is started", marks a new start of the power daemon. | A log excerpt in a public forum; the owner's log has no restart in it | 2026-12-25 |
| 7 of 231 task reviews have a `DIFF` that ends in `HEAD`. Two task reviews were dispatched twice with the same `DIFF`. | All reviews | 2026-12-25 |
| A `DarkWake` does not end sleep: it lasts up to 136 minutes, and agents do not work in it. In 14.4 hours of dark wake, agents wrote 14 records, all in stretches of seconds. In 21.8 hours awake they wrote 20,312. | The sleep log against the subagent records of the longest run, in check RC1 | 2026-12-24 |
| Each of 90,518 `usage` records has all five token counts. | All transcripts, each file name once | 2026-12-24 |
| Reading 2 GB in 1,409 transcript files takes about 1 second. | A Python script | 2026-12-24 |
| List prices per million tokens of Opus, Sonnet, Haiku and Fable. Haiku 5.5 has a higher price for a request over 100,000 input tokens. | The pricing page of the Claude documentation | 2026-12-24 |

## Real-service checks

| Id | Do this, and expect this | After task | Needs | Who | Result |
|---|---|---|---|---|---|
| RC1 | Run the script on the longest measured run. Expect 23 tasks, 5 passed first reviews, and hours and cost that agree with the spec's Context, or a named reason for each difference. | 5b | The owner's transcripts | craft | passed, 2026-12-25, last run after the fixes of the branch review. 23 tasks, 5 passed first reviews, 48.9 h, $220; see below |

RC1 failed at first, after Task 5, because dark wake counted as awake; Task 5b corrected it. The differences that are left, against the numbers in the spec:

- Agents 18.4 h and asleep 15.9 h, against 20.0 and 14.4. The time of the dispatches is the same (34.3 h against 34.4). The script takes the sleep in it from the sleep log.
- Main session $56 against $72. $20 of it was spent after the last dispatch, which R19 leaves out.
- 31 fix rounds against 32. One re-review has no verdict, because its dispatch failed.

## Code-level decisions

C1 The script is a small package with a pure core. Reading, writing and printing are separate modules around it.
C2 The core gets the time asleep and the task sizes as plain values. No interface is defined, because each source has one implementation.
C3 An unknown number is `None`. The summary prints `unknown`, the history file holds `null`.
C4 One exception, `NumbersNotAvailable`, carries the reason why there is no number at all. Only `cli.main` catches it.
C5 A role is an enum value, chosen in one function. No behavior differs by role, so there is no class per role.
C6 Cost is computed per request and then added up, because the price of Haiku depends on the length of each request.
C7 A fix round is counted by its re-review, so inline mode and subagent mode count the same way.
C8 The standing-answer rules are the file `phases/standing-answer.md`.

## Class diagram

Every part is new. An arrow means "uses".

```
skills/build/scripts/run_report/

__main__.py ──> cli.main(argv) -> int
                  ├──> TranscriptStore(config_folder)
                  │       .run_of(plan: Path) -> Run              raises NumbersNotAvailable
                  │       └──> records    has_known_shape is_from_the_user prompt_of time_of
                  │                       blocks_of requests_of verdict_of; NumbersNotAvailable
                  ├──> sleep_log.asleep_during(log: str, span: Span) -> Timeline | None
                  ├──> GitCheckout(folder)
                  │       .name -> str
                  │       .added_lines(commit_range: str) -> int | None
                  ├──> run_numbers.measure(run, asleep, sizes) -> RunNumbers
                  ├──> summary.render(title, numbers) -> str
                  └──> HistoryFile(path).record(title, numbers) -> None

core (imports nothing from the modules above)

Span(start, end)               .hours
Timeline(spans)                .overlap(other) .minus(other) .within(span) .hours
Role (enum)                    FIRST_BUILD FIX_ROUND FIRST_REVIEW RE_REVIEW BRANCH_REVIEW OTHER
DispatchBlock                  parse(prompt) -> DispatchBlock; .role .task .plan .workdir .commit_range
Request(model, tokens)         one paid request
Dispatch(block, span, requests, verdict)
Run(windows, dispatches, main_requests, waiting)
PriceList(read_on, prices)     .cost_of(request) -> float | None
Cost(by_role, main, unpriced_tokens)    .total -> float | None
RunNumbers(period, hours, cost, tasks, sizes)
```

`Title(repository, plan)` names a run in the summary and the history file.

## Decisions taken

Standing answer: on, 2026-12-25. The user also approved the push of `feat/faster-runs` and its pull request, once every task is ticked and phase 6 is done.

| Id | Task | Question | Choice and reason | Other options |
|---|---|---|---|---|
| D1 | 9b | A new session enters phase 6 only while the branch has no pull request, so nobody marks a draft ready once its last check passes (R16). Who does? | A new Task 9b adds a resume point to `SKILL.md`. Checks that wait for a key or a device usually pass in a later session, so without it R16 holds only inside one session. | Leave it to the user to name the phase `finish`; describe it in the README only |
| D2 | 9b | What does a new session do with a draft whose checks have all passed or been waived? The plan expected that it does not resume there. | It resumes there too, writes the results into the description and marks the pull request ready. R16 asks for that, and a session can end between the last check and that step. Both trials did it without a rule. A draft of a plan with no real-service check stays as it is, because craft did not open it as one | Keep the expectation, which leaves such a draft unfinished; ask the user each time |
| D3 | 9b | How does a new session know that craft opened the draft for its checks, and not the user for another reason? | The description of the pull request lists the real-service checks, which phase 6 puts there only for such a draft. Without that, a draft that the user made would be marked ready with no approval behind it. With several repositories, only the drafts of repositories that a check covers count | The plan has real-service checks (D2 at first), which also fits a draft of the user; a mark in the plan, which is one more state to keep |
| D4 | 9 | When the last check of a draft passes, does craft ask for the push of the plan commit with the results before it marks the pull request ready? | No. Each result is written into the plan and committed as soon as its check passes. After the last one, craft writes the results into the description, marks the pull request ready, and then asks for the push of the plan commit. R16 says that the approval of the draft covers marking it ready, and the description already shows the results | Ask for the push first, as the review of task 9 suggested, which holds the pull request until the user answers |
| D5 | 9, 9b | May a draft be marked ready while the fix of a failed check is only in the local branch? | No. Craft asks for the push of the fix, and marks the pull request ready only when the branch on the remote has it. When the user declines, it stays a draft. A commit that only writes results into the plan does not hold it up (D4). Otherwise the user could merge the defect that the check found, which goal G3 is about | Mark it ready and tell the user that a push is missing |
| D6 | 9 | Does a check that passed stay passed when a later commit changes what it tried? | No. Phase 6 sets it back to `open` and runs it again. The tests use a fake for that behavior, so nothing else would notice a break (G3) | Run every check again in phase 6, which repeats paid calls for nothing in most runs |
| D7 | 5 | What happens to the history line when a run is measured again after the sleep log or the worktree is gone? | When the run has not grown, which its unchanged total time shows, `HistoryFile.record` keeps the earlier `hours` as a whole when the new time asleep is unknown and the earlier one was not, and the earlier `sizes` as a whole when the new ones miss more tasks. The printed report still shows what is known now. The history is the only place where these numbers last (G4) | Replace the line as before, which loses them; refuse to write, which also loses a better cost |
| D8 | 3 | Which record ends a wait that began when a turn ended? | Only a prompt of the user. An assistant record or a finished subagent cancels the wait, because the session works again. Other user records, such as the summary of a compacted session and the output of a local command, change nothing. They hid 145 hours in 16 gaps of the real sessions | List the records to skip by name, which misses the next new kind |

## Tasks

### Task 1 — Time spans and dispatch blocks  `[x]`
- Goal: the core can add and subtract stretches of time, and knows the role and the task of a dispatch.
- Spec: R18, R20 (roles and hours), AC12.
- Size: ~270 lines.
- Files: create `skills/build/scripts/run_report/__init__.py`, `timeline.py`, `dispatch.py` in the same folder, `tests/run_report/__init__.py` when the other test folders have one, `tests/run_report/test_timeline.py`, `test_dispatch.py`; modify `pyproject.toml` (`pythonpath` adds `skills/build/scripts`).
- Design:
  - `Span(start: datetime, end: datetime)`, frozen; an end before the start is a `ValueError`. `Timeline(spans: Iterable[Span])` keeps sorted spans that do not touch; its operations return a new `Timeline`.
  - `DispatchBlock.parse(prompt: str) -> DispatchBlock | None`: `None` when the text has no `PLAN:` line. Fields: `plan: Path`, `role: Role`, `task: str | None`, `workdir: Path | None`, `commit_range: str | None`.
  - Role: `SCOPE: branch` is `BRANCH_REVIEW`; `ROLE: reviewer` is `RE_REVIEW` with a `FINDINGS:` line and `FIRST_REVIEW` without; `ROLE: builder` is `FIX_ROUND` with `FINDINGS:` and `FIRST_BUILD` without; anything else is `OTHER`. `task` is set only when the `TASK:` line names exactly one task, as `9` or `9b`.
- Pattern: value object, because spans are compared and combined by value.
- Test cases:
  - unit, timeline: no spans; one; two apart; overlapping; touching; one inside another; `minus` that cuts a span in two, removes it whole, or misses it; `within` across an edge; `hours` of 90 minutes is 1.5; an end before the start is refused.
  - unit, dispatch: each role; a task with a letter; two tasks on one line give no task; a path with spaces; no `PLAN:` line; an empty `FINDINGS:` line counts as none.
  - integration: none, no input or output.
  - interactions: the same span twice; subtracting a timeline from itself.
- References: core.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: none.

### Task 2 — Prices and run numbers  `[x]`
- Goal: from a run, the time asleep and the task sizes, the core computes every number of R20.
- Spec: R19, R20, R21, R23, AC12.
- Size: ~300 lines.
- Files: create `prices.py`, `run.py`, `run_numbers.py` in the package, `tests/run_report/builders.py`, `test_prices.py`, `test_run_numbers.py`.
- Design:
  - `Tokens(input, cache_write_5m, cache_write_1h, cache_read, output)`; `Request(model, tokens)`. `Price` has the same five fields per million tokens. `PriceList.cost_of(request)` picks the long-request price when the model has one and all input tokens together are above 100,000. A model that is not listed gives `None`.
  - `LIST_PRICES`: `claude-opus-5-6` and `claude-opus-5-5` 4, 5, 8, 0.20, 20; `claude-sonnet-5-6` and `claude-sonnet-5-5` 2, 2.50, 4, 0.10, 10; `claude-haiku-5-5` 0.10, 0.125, 0.20, 0.01, 0.50, and for a long request 0.50, 0.625, 1, 0.05, 2.50; `claude-fable-5-2` 8, 10, 16, 0.20, 40. In the order input, 5-minute write, 1-hour write, read, output. Read on 2026-12-24.
  - `measure(run: Run, asleep: Timeline | None, added_lines: Mapping[str, int | None]) -> RunNumbers`.
  - `Hours(total, agents, asleep, waiting, other)`: agents is the union of the dispatches without sleep; waiting is the waiting time without sleep and agents; other is what is left. With `asleep=None`, `asleep` is `None` and nothing is subtracted for it.
  - `Cost(by_role, main, unpriced_tokens)`; `unpriced_tokens` maps a model name to its tokens.
  - `Tasks(count, passed_first_review, fix_rounds)`: a task is a distinct `task` of the first builds and first reviews. It passed when its earliest first review approves. `fix_rounds` counts the re-reviews of tasks that have a verdict.
  - `Sizes(median, above_cap, missing)`, with `SIZE_CAP = 300`. `median` is `None` when every size is missing.
- Pattern: none needed.
- Test cases:
  - unit, prices: each token kind alone; Haiku at 100,000 and at 100,001 input tokens; an unknown model; a request with no tokens.
  - unit, numbers: agents that overlap count once; sleep during a dispatch, during waiting, and across the edge of both; waiting while an agent works does not count; two windows add up; unknown sleep; a role with no dispatch costs 0; a first review without a verdict; a task with a second first review; sizes 300 and 301; an even and an odd number of sizes; every size missing; a run with no tasks.
  - integration: none.
  - interactions: sleep, waiting and an agent in the same hour add up to the total.
- References: core.md, testing.md, stacks/python.md.
- Complexity: complex. Depends on: 1.

### Task 3 — Read a run from the transcripts  `[x]`
- Goal: `TranscriptStore.run_of(plan)` returns the run of a plan file from every session that dispatched for it.
- Spec: R18, R19, R20 (waiting), R23, R24, AC12, AC13.
- Size: ~300 lines.
- Files: create `transcripts.py` in the package, `tests/run_report/session_files.py` (writes made-up sessions), `tests/run_report/test_transcripts.py`.
- Design:
  - The store reads `<config_folder>/projects/*/<session>.jsonl` and `<session>/subagents/**/*.jsonl`. It opens a session only when a subagent file of it holds the text of the plan's path, and compares the `PLAN:` path after `resolve()`.
  - A dispatch lasts from the first to the last timestamp of its file. Requests are taken once per `message.id`. A model named `<synthetic>` is not a request. The verdict comes from the last `VERDICT:` line of the last assistant text that has any text.
  - The window of a session runs from its first to its last dispatch of this plan. A dispatch with no `PLAN:` line that starts inside the window belongs to the run as `OTHER`. One with another plan does not.
  - Main requests are those of the session's own records inside the window.
  - Waiting: from the call of `AskUserQuestion` to its result, and from a `turn_duration` record without pending agents to the next user record with `origin.kind` = `human`. An assistant record or a `task-notification` before it cancels the wait; any other user record does not (D8).
  - A line that is not a JSON object is skipped. `NumbersNotAvailable` is raised when the projects folder is missing ("no transcripts in <folder name>"), when no dispatch names the plan ("no dispatch names this plan"), when dispatches exist but not one record has a timestamp and usage, and when a record of the run lacks a field that the reader needs, also when the other records are complete (both "unknown transcript format"). A file that cannot be read stops the report only when it belongs to a session of the run ("cannot read <file name>: <error>").
- Pattern: none needed.
- Test cases:
  - unit: none, the module only reads files.
  - integration, on made-up files: one session with a build, a review and a re-review gives exact spans, requests and verdicts; a repeated `message.id` counts once; a broken line in the middle; a subagent file cut off in its last line; a question answered after 10 minutes; a prompt typed 20 minutes after the turn ended; a turn that ended while an agent ran; a task notification is not waiting; each reason of `NumbersNotAvailable`; one record without a needed field among complete ones; a prompt that is a list of blocks.
  - interactions: one session with two plans, two sessions with one plan, a plan path given as a relative path and through a symbolic link.
- References: core.md, testing.md, stacks/python.md.
- Complexity: complex. Depends on: 1, 2.

### Task 3b — Task names of real dispatches  `[x]`
- Goal: a dispatch names its task as real dispatch blocks write it.
- Spec: R18, R20 (tasks), AC12.
- Size: ~20 lines.
- Files: modify `dispatch.py` in the package, `tests/run_report/test_dispatch.py`.
- Design:
  - The `TASK:` line may hold `9`, `9b`, `Task 9` or `Task 9b`. `task` is always the bare number with its letter, so both forms name the same task. A line that names several tasks, or holds other text, still gives no task.
  - A `DIFF:` line with nothing after it gives `commit_range=None`, as the other empty fields do. This closes the open minor finding of Task 1.
- Pattern: none needed.
- Test cases:
  - unit: each of the four forms; two tasks written as `Task 3, Task 4`; a task with a title after the number gives no task; an empty `DIFF:` line.
  - integration: none, no input or output.
  - interactions: a build that says `Task 9` and a review that says `9` belong to one task.
- References: core.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: 1.

### Task 4 — Sleep log and task sizes  `[x]`
- Goal: the script knows when the Mac slept, and how many lines each task added.
- Spec: R1 (what counts), R20, R23, R24.
- Size: ~250 lines.
- Files: create `sleep_log.py`, `git_checkout.py` in the package, `tests/run_report/test_sleep_log.py`, `test_git_checkout.py`.
- Design:
  - `read_sleep_log() -> str | None` runs `pmset -g log`; `None` when the command does not exist or fails. `asleep_during(log: str, span: Span) -> Timeline | None`: `None` when the first dated line is later than the start of the span. Sleep that is still open at the end of the log ends at the end of the span.
  - `GitCheckout.added_lines(commit_range)` adds up `git -C <folder> diff --numstat <range>` and leaves out binary files and files that do not count. `None` when git fails or the folder is gone.
  - What does not count: lock files (`*.lock`, `package-lock.json`, `pnpm-lock.yaml`), `*.snap`, `*.min.js`, `*.map`, `*.json`, `*.csv`, `*.svg`, and any file below a folder named `fixtures`, `__fixtures__`, `generated` or `__generated__`.
  - `GitCheckout.name` is the folder name of the main checkout, also in a worktree, and the folder's own name outside a repository.
- Pattern: none needed.
- Test cases:
  - unit, sleep log: one sleep; `Assertions` and `Kernel` lines between sleep and wake; `DarkWake` ends sleep; two `Sleep` lines in a row; sleep across each edge of the span; a log that starts at, before and after the span; an open sleep; an empty log; time zones with and without an offset change.
  - integration, real git repository in `tmp_path`: counted and uncounted files in one range; a renamed file; a binary file; a range that does not exist; a folder that does not exist; the name in a main checkout and in a worktree.
  - interactions: none, both parts only read.
- References: core.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: 1.

### Task 5 — Summary, history file and command line  `[x]`
- Goal: `python3 skills/build/scripts/run_report <plan file>` prints the summary and keeps the history.
- Spec: R20 to R24, AC12, AC13, AC14.
- Size: ~300 lines.
- Files: create `summary.py`, `history.py`, `cli.py`, `__main__.py` in the package, `tests/run_report/test_summary.py`, `test_history.py`, `test_command_line.py`; modify `run_numbers.py`, `test_run_numbers.py`.
- Design:
  - `RunNumbers` gets `period: Span`, from the start of the first window to the end of the last one, filled by `measure`. The summary and the history line take the first and last day from it, in the computer's local time.
  - `Title(repository: str, plan: str)`. The plan's name is the folder of `plan.md` or `spec-plan.md`, otherwise the file name without its ending.
  - `render(title, numbers) -> str` gives the five lines of the spec. Unknown numbers read `unknown`. Unknown sleep adds "times may include sleep". Unpriced models and tasks without a size are named with their count.
  - `HistoryFile.record` reads the lines, drops the one with the same title, adds the new one, and replaces the file through a temporary file in the same folder. It keeps lines it cannot read. The folder is created when it is missing.
  - `main(argv: Sequence[str], environ: Mapping[str, str]) -> int` is the only place that builds the readers. Exit codes 0, 1 and 2 as in the spec. A history file that cannot be written adds one line to standard error and still returns 0.
  - `__main__.py` checks the Python version before it imports anything from the package, so an old Python prints `numbers not available: Python 3.11 or later is needed`.
- Pattern: none needed.
- Test cases:
  - unit, numbers: the period of one window, and of two windows given out of order.
  - unit, summary: a run within one day and one over several days; a full set of numbers against the exact text; each unknown number; one task in the singular.
  - integration, history: no file yet; another run's line stays the same, byte for byte; the same run twice leaves one line; a broken line is kept; a folder that cannot be written.
  - integration, command line: a run over two sessions with a real git repository prints the exact text (AC12); `--no-history` writes nothing; no dispatch for the plan returns 1 with one line; no argument, two files and an unknown option return 2; the package starts as a folder with `python3 <folder>`.
  - interactions: the same run measured twice with different numbers keeps the later ones.
- Writers: `craft/runs.jsonl` is written only by `HistoryFile.record`.
- References: core.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: 2, 3, 3b, 4.

### Task 5b — Dark wake and sleep during a wait  `[x]`
- Goal: the hours of the report say when agents really worked and how long the run waited, also when the Mac slept.
- Spec: R20 (hours), R23, AC12.
- Size: ~60 lines.
- Files: modify `sleep_log.py`, `run_numbers.py` in the package, `tests/run_report/test_sleep_log.py`, `test_run_numbers.py`, and `test_command_line.py` when its expected text changes.
- Design:
  - Only a line of kind `Wake` ends sleep. A `DarkWake` line neither starts nor ends it. This replaces the rule of Task 4.
  - `measure` splits the run time into parts that never overlap. Agents: the dispatches without the time asleep. Waiting: the waiting time without the agents, also while the Mac is asleep. Asleep: the time asleep without the waiting time. Other: what is left. This replaces the order of Task 2. With `asleep=None` nothing changes.
- Pattern: none needed.
- Test cases:
  - unit, sleep log: a `DarkWake` between two `Sleep` lines gives one sleep; a `DarkWake` and then a `Wake` ends the sleep at the `Wake`; a `DarkWake` with no `Sleep` before it gives no sleep; a log that ends in dark wake is an open sleep.
  - unit, numbers: sleep that lies wholly inside a wait counts as waiting only; sleep across the edge of a wait is split; sleep during a dispatch still counts as asleep.
  - integration: the command line test still prints the exact text.
  - interactions: a wait, a dispatch and sleep in the same hour count as waiting; the parts add up to the total.
- References: core.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: 5.

### Task 6 — Planning rules  `[x]`
- Goal: a plan holds small tasks, measured facts, interaction cases, writers and real-service checks.
- Spec: R1 to R5, AC1, AC2, AC3.
- Size: ~50 lines.
- Files: modify `skills/build/phases/4-plan.md`, `phases/small.md`, `briefs/reviewer.md`.
- Design:
  - `4-plan.md`: a new step after step 1 to measure the facts a rule relies on, with a throwaway script, a browser or a real call, outside the repository. Step 4's template gets the two sections of the spec's contract after Conventions, and the task lines `Size`, `Writers` and `interactions`. The self-check asks for: no task above 300 lines without a reason; every fact measured or behind a check; a check for behavior that the tests cover only with a fake. The Rules say what counts as a line and that a search of the code finds the writers.
  - `small.md`: the same two sections and task lines in its template, and one sentence that points to the rules of `4-plan.md` for them.
  - `reviewer.md`, task scope: the listed interaction cases have tests, and a writer of the task's data that the plan neither covers nor leaves out is a finding at the plan's `Writers` line.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes (budgets, links).
  - integration, trials at phase 4 before and after the change: a spec whose rule depends on what a small bundled renderer draws for an unset value (AC1), whose data has a second writer in the code (AC2), and which calls a payment service that the tests fake (AC3).
  - interactions: one trial holds all three.
- References: core.md.
- Complexity: normal. Depends on: none.

### Task 7 — Execute rules  `[x]`
- Goal: phase 5 asks for missing keys, runs real-service checks in time and splits a task that grows.
- Spec: R2 (facts reach the builder), R6, R9, R10, AC4 (keys), AC6, AC10.
- Size: ~50 lines.
- Files: modify `skills/build/phases/5-execute.md`, `phases/small.md`, `briefs/builder.md`, `briefs/reviewer.md`.
- Design:
  - `5-execute.md`, section 1: a paragraph on keys, before the mode question. Section 2: a step between Fix and Tick runs the checks of this task; a failed one is a fix round; one that lacks something stays open. Section 4: a row for `partial`. Section 5: the bullet on a larger task becomes the split of R9, and still asks when no working part can be cut off.
  - The order for a partial task: change the plan (the task keeps what is built, `Task 9b` gets the rest), commit it, then check, review and tick the first part.
  - `builder.md`: the 450-line rule, how to count, the `partial` status and the `REMAINING` line.
  - `builder.md` and `reviewer.md`: the section Measured facts joins the plan sections that they read for a task, so that nobody guesses what was already measured.
  - `small.md`: a part of a split task is not a fourth task.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes.
  - integration, trials before and after: a plan with a check whose key is missing and another whose key is present in `.env` with a marker value (AC4: the question names the first key, and the marker is in no transcript); a task that generates about 700 plain lines of code (AC6); a task with a check that fails at first (AC10).
  - interactions: a partial task that also has a check: the check runs after the part that it needs.
- References: core.md.
- Complexity: normal. Depends on: 6.

### Task 8 — Standing answer  `[x]`
- Goal: with the standing answer on, craft decides inside its limits, logs each decision, and redesigns a stuck task once.
- Spec: R7, R11, R12, R13, AC4 (offer), AC7, AC8, AC9.
- Size: ~80 lines.
- Files: create `skills/build/phases/standing-answer.md`; modify `phases/5-execute.md`, `checker/config.py` (required file), `tests/checker/test_integration.py`.
- Design:
  - `standing-answer.md`: when to read it; what craft decides and what it still asks (the two lists of R11, and "when it is not clear, ask"); the template of `Decisions taken` and one commit per decision; the redesign of R13 in four steps; that a plan or spec changed this way does not pass its gate again.
  - `5-execute.md`: the offer in the mode question, recommended, in both modes and tiers; the link; the rows and stop conditions that differ when it is on (`needs-decision`, two failed rounds, a wrong plan).
- Pattern: none needed.
- Test cases:
  - unit: a plugin without the new file is reported by the checker.
  - integration, trials before and after: a builder's `needs-decision` about a detail inside a goal (AC7); one about dropping a goal, and one about who pays a fee (AC8); a task with two failed rounds in its history, with the standing answer on and off (AC9).
  - interactions: two decisions on one task leave two commits and two entries.
- References: core.md, stacks/python.md.
- Complexity: complex. Depends on: 7.

### Task 9 — Finish rules  `[x]`
- Goal: no pull request looks ready while a check is open, and the final report has the decisions, the checks and the numbers.
- Spec: R14 to R17, R23, AC11, AC15.
- Size: ~50 lines.
- Files: modify `skills/build/phases/6-finish.md`, `phases/multi-repo.md`.
- Design:
  - `6-finish.md`: after the fixes of the branch review, run every open check that can run; a failure goes to the step that fixes findings. The report step runs `python3 <this skill's folder>/scripts/run_report <plan file>` and shows its output, or its reason. The question about the pull request names the open checks, says "draft", offers to waive, and covers marking it ready later. The pull-request section puts open checks first in the description.
  - `multi-repo.md`: a check belongs to the repositories of the tasks it covers; only their pull requests are drafts; the script runs once, for the home's plan.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes.
  - integration, trials before and after, up to the question: one open check for lack of a key, with two logged decisions and one waived check in the plan (AC11, AC15); the script made to fail by a missing Python (AC15).
  - interactions: one passed, one open and one waived check in the same plan.
- References: core.md, git-github.md.
- Complexity: normal. Depends on: 5b, 8.

### Task 9b — Resume a draft pull request  `[x]`
- Goal: a new session finds a draft pull request that still waits for a check, and finishes it.
- Spec: R16.
- Size: ~5 lines.
- Files: modify `skills/build/SKILL.md` (section 1, the list of resume points), `skills/build/phases/multi-repo.md` (its own resume rule, which names only a repository without a pull request).
- Design: one more resume point after "every task ticked and no pull request": every task is ticked, the pull request of the branch is still a draft or its title starts with `WIP`, and its description lists real-service checks of the plan (D3). It holds also when every check has passed or been waived (D2): then no check runs, and the draft is finished. It leads to the real-service checks of phase 6 and to the rules there about a draft whose last check passes. The sentence names the step by its content or its number, as the file does elsewhere. It does not repeat the branch review, and no rule of phase 6 is written twice. In `multi-repo.md` the same point holds for the draft of each repository that a check covers.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes (budget, links).
  - integration, trials before and after, with a stand-in `gh` on the path that reports a draft pull request and logs its calls: one open check that can run and passes. Expect that the check runs, its result is in the plan and in the description, and the pull request is marked ready.
  - interactions: the same branch with every check passed or waived: no check runs again, the description gets the results, and the pull request is marked ready. A draft whose description lists no check does not resume there, also when the plan has checks or has none: it is neither edited nor marked ready.
- References: core.md, git-github.md.
- Complexity: normal. Depends on: 9.

### Task 10 — README  `[x]`
- Goal: the README says what changed for the user.
- Spec: R7, R15, R21, R22, AC16.
- Size: ~45 lines.
- Files: modify `README.md`.
- Design: under "What it does": the standing answer and its limits, draft pull requests with open checks. A section "Run numbers" with the command, what is counted, where the history file is and what it holds, and the Python version. The repository layout names the script. The commands under "Working on the plugin itself" stay as they are.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes (links, portable paths).
  - integration: the command of the README runs as written on a plan of this repository.
  - interactions: none, documentation only.
- References: core.md.
- Complexity: normal. Depends on: 9b.

## Coverage

| Spec item | Task |
|---|---|
| G1 | 7, 8 |
| G2 | 6, 7 |
| G3 | 6, 7, 9 |
| G4 | 1 to 5b, 9 |
| R1 to R5 | 6; what counts as a line also 4 |
| R6, R9, R10 | 7 |
| R7, R11, R12, R13 | 8 |
| R14 to R17 | 9; resuming a draft (R16) 9b |
| R18 to R20 | 1, 2, 3, 3b, 5b |
| R21 | 2, 5 |
| R22 | 5 |
| R23 | 2 to 5, 9 |
| R24 | 3, 4, 5 |
| AC1 to AC3 | 6 |
| AC4 | 7, 8 |
| AC6, AC10 | 7 |
| AC7 to AC9 | 8 |
| AC11, AC15 | 9 |
| AC12, AC13 | 3, 3b, 5 |
| AC14 | 5 |
| AC16 | every task |
