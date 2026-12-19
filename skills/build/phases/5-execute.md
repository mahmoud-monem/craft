# Phase 5 — Execute

Build the plan one task at a time, test first, with a fresh review of every task.

## 1. Choose the mode

Before the first task, recommend one mode with a one-line reason and wait for the user's choice. **Gate.** Approval of the plan is not a choice of mode. Ask again when you resume this phase in a new session.

- **Subagent-driven**: four or more tasks, independent tasks, or a session context that is already large. A builder subagent does each task.
- **Inline**: up to three small, tightly coupled tasks. You are the builder.

In both modes the reviewer is a fresh subagent.

## 2. The task loop

Take the first unticked task of the plan. Tasks run one at a time, in plan order.

1. **Build.** Subagent-driven: dispatch a builder with the block in section 3. Inline: read [builder.md](../briefs/builder.md) and the references the task names, then follow that brief's loop and rules yourself, without its report. Either way the result is one commit for the task.
2. **Check.** Subagent-driven: run the task's test command yourself and read the output. If it fails, send the output to the builder as a fix round.
3. **Review.** Dispatch a fresh reviewer on the task's commits.
4. **Fix.** Findings go into a fix round: a builder dispatch that carries `FINDINGS`, or you in inline mode. The fix is a follow-up commit, reviewed again by a dispatch that carries `FINDINGS` and whose `DIFF` covers only the fix commits. A fix round that a failed check or the debug skill starts counts too. After two fix rounds, stop and bring the open findings to the user.
5. **Tick.** Tick the task in the plan file and commit the tick. List each minor finding left unfixed in the body of that commit.

A task passes when the reviewer reports no blocker and no major finding. Fix a minor finding when it is cheap.

On resume, commits after the last commit that changed the plan file mean that the task is already built: go on at step 2. For uncommitted changes that an interrupted task left behind, ask the user whether to keep them.

## 3. Dispatch blocks

Dispatch a subagent in the named role with exactly this block. Pass paths, never file content. Every path is absolute. Model tier: balanced, or strongest for a task marked `complex`.

```
Read the BRIEF file first and follow it. If you cannot read it, reply `NO BRIEF: <reason>` and stop.
ROLE: builder
BRIEF: <briefs/builder.md, in this skill's folder>
WORKDIR: <the checkout or worktree that holds the branch>
SPEC: <the spec>
PLAN: <the plan>
TASK: <task id>
REFS: <the references the task names, core.md first>
FINDINGS: <only in a fix round: the open finding lines, verbatim; or the failing output; or the root cause and regression test from the debug skill>
```

```
Read the BRIEF file first and follow it. If you cannot read it, reply `NO BRIEF: <reason>` and stop.
ROLE: reviewer
BRIEF: <briefs/reviewer.md, in this skill's folder>
WORKDIR: <the checkout or worktree that holds the branch>
SPEC: <the spec>
PLAN: <the plan>
TASK: <task id>
SCOPE: task
DIFF: <commit before the task>..<last commit of the task>
REFS: <the references the task names, core.md first>
FINDINGS: <only in a re-review: the earlier finding lines, verbatim>
```

The briefs are [builder.md](../briefs/builder.md) and [reviewer.md](../briefs/reviewer.md). With a combined `spec-plan.md`, SPEC and PLAN are the same file.

## 4. Act on the reports

Builder report:

| `STATUS` | Do this |
|---|---|
| `done` | Go on with step 2 of the loop. |
| `blocked` | Read the reason. For a test that fails for an unexpected reason, use the debug skill, then give its root cause and regression test to the builder as a fix round. For a plan that is wrong, follow section 5. |
| `needs-decision` | Ask the user. Write the decision into the task in the plan, commit it, and dispatch the builder again. |

Reviewer report: one line per finding, then `VERDICT: approve` or `VERDICT: changes-required`.

- Findings go into step 4 of the loop.
- When you disagree with a finding, or the builder disputes one in `DEVIATIONS`, tell the user the finding and both reasons. Never drop a finding silently.

## 5. Stop conditions

- **The plan is wrong.** Stop, tell the user what does not hold, and propose the change to the plan. The changed plan passes its gate again. Do not improvise a design change.
- **The task is larger than planned.** Stop and propose how to split it.
- **The work outgrew its tier.** Stop and propose the higher tier.

When every task is ticked, go to phase 6.
