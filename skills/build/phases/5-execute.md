# Phase 5 — Execute

Build the plan one task at a time, test first, with fresh reviews.

## 1. Choose the mode

Before the first task, read the plan's tasks, offer both modes, mark one as recommended with a one-line reason from this plan, and wait for the user's choice. **Gate.** Approval of the plan is not a choice of mode.

- **Native**: this session builds, and a fresh reviewer checks each part. Recommend native when tasks mostly build on each other, change the same files, or form a small or medium plan with few `complex` tasks. Say in the question that native builds with this session's model, and name that model when known.
- **Subagent-driven**: a fresh builder builds each task, and a fresh reviewer checks it. Recommend subagents when most tasks are independent or many are `complex`.

Ask again when resuming this phase in a new session (recommending the latest `Mode:` line). When the request already names the mode, skip asking for it and report any missing keys. After a compaction in the same session, ask nothing.

In native mode, read [native.md](native.md) and follow it. When switching from `native` to `subagents`, first follow "Change the mode" in [native.md](native.md).

**Keys.** Before asking, check every key required by the plan's real-service checks by presence only (`grep -qE "^(export )?NAME=[\"']?[^\"'#[:space:]]" .env` or `test -n "$(printenv NAME)"`). Never read or print files or values, and never ask the user to paste a secret into chat. Name each missing key and its file in the question.

**New session.** When this session wrote the plan, put "continue in a new session" first and recommend it so execution turns do not keep re-paying for planning context. If picked, give this command with the absolute path and stop:

```
cd "<the checkout or worktree that holds the branch>" && claude "/craft:build execute"
```

On Antigravity, name the checkout and the request `execute` instead. Do not offer this when resuming a plan.

**Automatic model and effort selection.** Run `printenv CLAUDE_CODE_SUBAGENT_MODEL_FORCE CLAUDE_CODE_SUBAGENT_MODEL` once before the first dispatch. Pick automatically without asking:

| Role | Normal task / part | `complex` task / part |
|---|---|---|
| Builder | `model: sonnet`, `effort: medium` | `model: sonnet`, `effort: high` |
| Reviewer | `model: sonnet`, `effort: medium` | `model: opus`, `effort: high` |

When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`, omit `model` and still pass `effort`. On Antigravity, omit both.

## 2. The task loop, subagent-driven

Take the first unticked task of the plan, one at a time in plan order.

1. **Build.** Dispatch a builder with the block in section 3 (one commit for the task).
2. **Check.** Run the task's test command yourself and read the output. If it fails, start a fix round with the output.
3. **Review.** Dispatch a fresh reviewer on the task's commits (or `FILES:` outside git).
4. **Fix.** Only when the review says `changes-required` or step 2 failed. Dispatch a new builder with every open finding (including minors) in `FINDINGS`; never resume an earlier builder. The fix is a follow-up commit; then return to step 2. A task with no prior review gets its first review on all its commits; otherwise it gets a re-review with `FINDINGS` and `DIFF` covering only fix commits. Fix rounds from failed checks or `craft:debug` count too. After two fix rounds, stop and bring the open findings to the user.
5. **Real-service checks.** Run each open check whose `After task` is this task unless the user runs it or something is missing. Record `passed, <date>` on pass; on failure, start a fix round (step 4) with its output. Leave skipped checks `open`, say why, and continue.
6. **Tick.** Tick the task in the plan and commit the tick (skip commit outside git). List open minor findings from an approval verbatim in that commit's body; they wait for phase 6 without starting a fix round.

On resume in git, inspect `git log --stat <merge base>..HEAD`, set aside commits of ticked tasks, and check if an unticked task is already committed (if so, continue at step 2). For uncommitted changes left by an interrupted task, ask whether to keep them.

## 3. Dispatch blocks

Pass absolute paths only, never file content. Both ends of `DIFF` are commit hashes, never `HEAD` or a branch name. Keep `FINDINGS` last. Outside git, pass `FILES:` instead of `DIFF:`.

```
Read the BRIEF file first, then every file in REFS in full, and follow the BRIEF. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: builder
BRIEF: <briefs/builder.md, in this skill's folder>
WORKDIR: <the checkout or worktree that holds the branch>
SPEC: <the spec>
PLAN: <the plan>
TASK: <task id>
REFS: <the references the task names, core.md first>
FINDINGS: <only in a fix round, always last: open findings verbatim, failing output, or debug root cause and regression test>
```

```
Read the BRIEF file first, then every file in REFS in full, and follow the BRIEF. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: reviewer
BRIEF: <briefs/reviewer.md, in this skill's folder>
WORKDIR: <the checkout or worktree that holds the branch>
SPEC: <the spec>
PLAN: <the plan>
TASK: <task id>
SCOPE: task
DIFF: <hash of commit before task>..<hash of task's last commit>
FILES: <only outside git, instead of DIFF: comma-separated relative paths>
REFS: <the references the task names, core.md first>
FINDINGS: <only in a re-review, always last: earlier finding lines verbatim>
```

The briefs are [builder.md](../briefs/builder.md) and [reviewer.md](../briefs/reviewer.md). With a legacy combined `spec-plan.md`, `SPEC` and `PLAN` are the same file.

## 4. Act on the reports

Builder report:

| `STATUS` | Action |
|---|---|
| `done` | Continue to step 2. |
| `partial` | Working part committed; split the task per section 5 using `REMAINING`. |
| `blocked` | For an unexpected test failure, use `craft:debug` and pass root cause and regression test to a new builder as a fix round. For a wrong plan, follow section 5. |
| `needs-decision` | Ask the user, write the decision into the task in the plan, commit, and dispatch a new builder. |

Reviewer report: findings, `REFS READ:`, then `VERDICT: approve` or `VERDICT: changes-required`.

- On an empty reply or missing `STATUS:`/`VERDICT:`, dispatch once more with the same block before stopping and reporting to the user.
- When `REFS READ` misses a file in `REFS`, dispatch one new reviewer with the same block and merge findings (blocker/major in either means `changes-required`; not a fix round). After a second miss, continue and report the skipped file.
- Never drop a disputed finding silently: present both sides to the user.
- On an invalid model error, report the failing alias (or `CLAUDE_CODE_SUBAGENT_MODEL` when forced) and ask; never fall back silently.

## 5. Stop conditions

- **The plan is wrong.** Stop, explain what does not hold, and propose the plan change. The revised plan passes its gate again.
- **Task split (`partial`).** Commit the working part with tests green. Keep what is built in the current task and add the rest right after it (`Task 9b`, same part, all task fields, updating any `After task` check that needs the rest), commit the plan, and run steps 2 to 6 on the first part. If no working part can be separated, stop and ask the user how to split.

When every task is ticked (and in native mode every part review is `approved`, `accepted`, or `none`), go to [phase 6](6-finish.md).
