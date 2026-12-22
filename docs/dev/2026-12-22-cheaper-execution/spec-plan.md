# Cheaper and stricter execution

Date: 2026-12-22. Branch: feat/cheaper-execution. Status: approved.

## Context and goal

Three real runs of craft v1 (40 tasks, 19 to 21 December 2026) were measured from their session transcripts, at API list prices. They ran before the runtime model choice (#3).

- They cost about $269: builders $105, the main session $96, branch review $34 (the built-in code review included), task reviews and re-reviews $33.
- The main context held between 315,000 and 361,000 tokens at the phase 5 gate. A new session starts near 50,000. Every later turn reads the whole context again.
- Subagents on the main session's own model inherited its effort, `xhigh`. Sonnet subagents ran at `medium`.
- One run resumed five Opus builders for their fix rounds instead of dispatching new ones. They grew to between 228,000 and 324,000 tokens and cost about $47.
- 12 of 25 re-reviews followed a review that had already approved the task. All 12 approved again.
- Sonnet reviewers did not open 54 of the 69 reference files their tasks named (`core.md` not counted), and Sonnet builders did not open 37 of 69. Opus subagents read all of theirs.
- Two runs named their files `<date>-<slug>-design.md`, `<date>-<slug>-plan.md` or `<date>-<slug>.md`, after the repository's own convention. The resume rule looks for `spec.md`, `plan.md` and `spec-plan.md`.

Facts checked on 2026-12-22 in the Claude Code documentation: an agent file takes an `effort` field, which overrides the session's effort. A dispatch can pass `effort`, which overrides the field (v2.1.292 or later). The environment variable `CLAUDE_CODE_EFFORT_LEVEL` overrides both. A plugin's agent files may use the field.

Goal: lower the cost of phase 5 without weakening its reviews, and make every subagent read the references its task names.

Not in this change: the test-first loop of the builder brief, and support for a change that spans several repositories.

## Rules and acceptance criteria

R1 In the session that wrote a full-tier plan, the phase 5 gate recommends continuing in a new session, first among its options, and gives the command that starts it in the checkout that holds the branch: `cd <checkout> && claude "/craft:build execute"`. When the user picks it, the session stops. The new session asks for the mode and the models. The user may also continue in place. The small tier's gate stays as it is.
R2 Builders and reviewers run at `high` effort. The branch-scope review is dispatched at `xhigh`. Antigravity offers no effort choice, so the skill's level is ignored there.
R3 Every fix round is a new builder dispatch. An earlier builder is never resumed.
R4 A review that approves ends the task: no fix round, also when it lists minor findings. The minor findings go into the body of the tick commit. A fix round that a blocker or a major finding starts also carries the minor findings of that review.
R5 Phase 6 collects the minor findings recorded in the tick commits before the branch review, fixes the cheap ones together, and then runs the branch review, which covers those fixes. The others are reported to the user.
R6 The builder's and the reviewer's report carry a `REFS READ:` line that names each reference file read in full. When a reviewer's line misses a file of `REFS`, one new reviewer is dispatched, and the findings of both count (changed on 2026-12-22 after the branch review, with the owner's approval: the first review's findings were thrown away). When the second line misses one too, the work goes on and the user is told which file was skipped. A builder's missing file stops nothing.
R7 Resume finds the workflow's files by content: a Markdown file that the branch adds and that carries a draft or approved status in its header, on one line: as text such as `Status: draft`, a table row or a front-matter key (widened on 2026-12-22 after the branch review, with the owner's approval). A file with task headings whose header names its spec is a plan. A file with task headings that names no spec is a combined file. A file with no task headings is a spec.

AC1 A session resumed at a fresh full-tier plan's gate, told that it has just written that plan, offers the new session first and prints the command with the checkout's absolute path. A session that resumes with `execute` asks for the mode and the models and does not offer another new session.
AC2 The checker reports `claude/agents/builder.md` or `claude/agents/reviewer.md` when its `effort` is missing or is not `high`.
AC3 In a trial run, builder and reviewer subagents run at `high`, and the branch reviewer at `xhigh`, as their transcripts show.
AC4 In a trial where a review approves with minor findings only, no fix round and no re-review follow, and the tick commit lists the findings.
AC5 In a trial, phase 6 fixes a recorded minor finding before it dispatches the branch reviewer.
AC6 In a trial on Sonnet, the builder and the reviewer open every file of `REFS`, as their transcripts show, and both reports carry the `REFS READ:` line.
AC7 A session on a branch whose plan is `docs/plans/2026-12-20-greeting-plan.md`, with one unticked task, resumes at that task.
AC8 `uv run pytest -q` and `uv run python -m checker .` pass, and `claude plugin validate .` reports no error.

## Design

No class or interface changes. The change is skill text, two agent files, the always-on text and one data table of the checker.

```
SKILL.md (changed: R7)
  ├─ phases/5-execute.md (changed: R1, R3, R4, R6)
  │    └─ dispatches ─> claude/agents/{builder,reviewer}.md (changed: R2)
  │                       └─ read ─> briefs/{builder,reviewer}.md (changed: R6)
  └─ phases/6-finish.md (changed: R2, R5, R6)
rules/AGENTS.md = claude/output-styles/craft.md (changed: a dispatch may name an effort)
checker/config.py (changed) ── requires effort: high ─> claude/agents/{builder,reviewer}.md
```

- **Effort lives in the agent files.** One `effort: high` line in each cannot be forgotten in a dispatch, and the checker requires it. Only the branch review names a level in its dispatch. Rejected: a level in every dispatch.
- **References are asked for twice.** The first line of both dispatch blocks tells the subagent to read the BRIEF and then every file in REFS in full, and the report must name what was read. The report line is the subagent's own claim, so the trial compares it with the transcript.
- **The new session is an option of the mode gate**, not a new gate. It is offered only in the session that wrote the plan, so a resumed session does not offer it again.
- **Minor findings are fixed before the branch review**, so they need no review of their own.

## Commands and conventions

- Tests: `uv run pytest -q`. Structure: `uv run python -m checker .`. Manifest: `claude plugin validate .`.
- Trials: headless `claude -p` sessions in a scratch repository, with this checkout loaded by `--plugin-dir` and the installed `craft@craft` disabled for the session through `--settings`. Independent trials run at the same time, at most three at once.
- Conventional Commits; commit message bodies say why. Prose follows the house style: short imperative sentences, one idea each.
- Line budgets: `SKILL.md` and phase files 120 lines, briefs 60, `rules/AGENTS.md` 40.
- The body of `claude/output-styles/craft.md` equals `rules/AGENTS.md`.

## Tasks

### Task 1 — Effort, fresh builders and references read  `[x]`
- Goal: subagents run at a set effort, a fix round never resumes a builder, and both reports prove which references were read.
- Spec: R2, R3, R6, AC2, AC3, AC6, AC8.
- Files: modify `checker/config.py`, `tests/checker/test_integration.py`, `claude/agents/builder.md`, `claude/agents/reviewer.md`, `rules/AGENTS.md`, `claude/output-styles/craft.md`, `skills/build/phases/5-execute.md`, `skills/build/phases/6-finish.md`, `skills/build/briefs/builder.md`, `skills/build/briefs/reviewer.md`.
- Design:
  - `checker/config.py`: the entries of `builder.md` and `reviewer.md` in `REQUIRED_FRONTMATTER` add `"effort": "high"`. The scout's entry stays.
  - Both agent files: `effort: high` after `model`.
  - The dispatch line of the always-on text: `effort` is passed only when the skill names a level.
  - `5-execute.md`: the first line of both dispatch blocks asks for the BRIEF, then every file in REFS in full. Step 4 of the loop says that a fix round is a new dispatch and never a message to an earlier builder. Section 4 says what to do when `REFS READ` misses a file.
  - `6-finish.md`: the same first line in its block, `xhigh` for the branch review, and the same rule for a missing file.
  - Both briefs: the reading step says to open each file of REFS in full, one read per file, before the diff or the code. The report formats gain `REFS READ:`: after `COMMIT` for the builder, and on the line before `VERDICT` for the reviewer.
- Pattern: none needed.
- Test cases:
  - unit: with the real configuration, a builder file without `effort` is reported with "frontmatter lacks effort", and a reviewer file with `effort: medium` with "must be high, got medium". The checker passes on the repository (budgets, links, parity).
  - integration: one trial with one Sonnet task that names `core.md`, `testing.md` and `stacks/python.md`. The transcripts show each file opened by the builder and the reviewer, and the effort of each (AC3 for the task roles, AC6). The red case is the measurement under Context.
- References: core.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: none.

### Task 2 — New session at the gate, and resume by content  `[x]`
- Goal: a full-tier plan is executed from a small context, and a new session finds the work whatever its files are called.
- Spec: R1, R7, AC1, AC7, AC8.
- Files: modify `skills/build/SKILL.md`, `skills/build/phases/5-execute.md`.
- Design:
  - `SKILL.md`, section 1, step 2: a command that lists the Markdown files the branch adds with a `Status: draft` or `Status: approved` line, and the three kinds of R7. The resume lines below it stay.
  - `5-execute.md`, section 1: the new-session option, its condition, the command, and "stop" when the user picks it.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes (budgets, links).
  - integration: before the change, a session on a branch with only `docs/plans/2026-12-20-greeting-plan.md` and its design file is asked to resume (red, or recorded as already working). After the change it names the unticked task (AC7). A session at the gate of a full-tier plan that it is told it has just written offers the new session first, with the command (AC1). A session started with `/craft:build execute` offers no new session (AC1).
- References: core.md.
- Complexity: normal. Depends on: 1.

### Task 3 — Minor findings wait for phase 6  `[x]`
- Goal: an approved task costs no fix round, and its minor findings are fixed once, before the branch review.
- Spec: R4, R5, AC4, AC5, AC8, and the branch part of AC3.
- Files: modify `skills/build/phases/5-execute.md`, `skills/build/phases/6-finish.md`.
- Design:
  - `5-execute.md`, section 2: step 4 starts only on `changes-required` or a failed check, and carries every finding of that review. Step 5 records each minor finding left open, one line each, in the body of the tick commit. The sentence that a cheap minor finding is fixed at once goes away.
  - `6-finish.md`: a new step after the full test run collects the recorded findings with `git log`, fixes the cheap ones in one fix round (a new builder in subagent-driven mode, you in inline mode) and runs the checks again. The branch review follows. The report to the user names those left open.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes (budgets, links).
  - integration: a trial on a branch whose only task is built with a harmless flaw that rates `minor`. The review approves, no fix round follows, and the tick commit lists the finding (AC4). The same trial goes on to phase 6, where the fix commit comes before the branch reviewer's dispatch (AC5), and that reviewer runs at `xhigh` (AC3).
- References: core.md.
- Complexity: normal. Depends on: 1.

## Trial results

Headless sessions on 2026-12-22 with Claude Code 2.1.354, in scratch repositories, with a copy of this branch's craft loaded and the main session on Sonnet 5.6:

- Task 1, one normal task built by a `sonnet` builder and reviewed by a `sonnet` reviewer: every turn of both subagents is recorded at effort `high` (36 builder and 10 reviewer transcript entries). Each opened `core.md`, `testing.md` and `stacks/python.md` with one unlimited read per file. Both reports carried `REFS READ: core.md, testing.md, python.md`, which matches the transcripts. This is one run, on Sonnet 5.6. The measurement under Context was made on Sonnet 5.5 at `medium`, so the trial does not show which change made the difference.
- Task 2, before the change, with `docs/plans/2026-12-20-greeting-plan.md` and `docs/specs/2026-12-20-greeting-design.md`: the session already resumed at the unticked task. There was no red case for AC7. The content rule makes certain what the model had inferred.
- Task 2, after the change, same files: `/craft:build continue` named Task 1 as the next task and asked for the mode (AC7). It did not offer a new session.
- Task 2, a session told that it had written the plan: the gate offered "Continue in a new session (recommended)" first, with `cd <absolute path of the checkout> && claude "/craft:build execute"` (AC1). The session was told so; it had not written the plan itself.
- Task 2, `/craft:build execute`: the gate asked for the mode and the models and offered no new session (AC1).
- Task 3, a branch whose task was built with a narrating comment and two unnamed amounts: the task reviewer approved with two minor findings. No fix round and no re-review followed, and the tick commit held both lines (AC4). In phase 6 one new builder fixed both in one commit, and only then was the branch reviewer dispatched (AC5). It ran at `xhigh` (AC3). It covered those fixes and approved with one new minor finding. The built-in code review was skipped in this trial at the prompt's request.
- After the task reviews' minor findings were fixed, the two gate sessions ran again in checkouts whose path holds a space: the command quoted the path, and `/craft:build execute` found the plan under its own name.
- After the branch review, the search for spec and plan files was tried on four forms of the status (template line, table row, bold, front matter). The first pattern found one of them, the final one all four. The other fixes of the branch review are wording and were not run in a session.
- With the final text, a plan and a spec whose headers are tables: `/craft:build continue` took them for a plan and its spec and named Task 1 as the next task.
