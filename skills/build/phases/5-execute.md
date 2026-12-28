# Phase 5 — Execute

Build the plan one task at a time, test first, with fresh reviews.

## 1. Choose the mode and the models

Before the first task, read the tasks of the plan, offer both modes, mark one as recommended with a one-line reason taken from this plan, and wait for the user's choice. **Gate.** Approval of the plan is not a choice of mode.

- **Subagent-driven**: a builder subagent builds each task, and a reviewer checks it. Recommend it when most tasks are independent, or many are `complex`.
- **Native**: this session builds, and a reviewer checks each part of the plan. Recommend it when the tasks mostly build on each other or change the same files, and few are `complex`. Recommend it too for a plan of up to three tasks, unless one of them is `complex`.

In both modes the reviewer is a fresh subagent. Say in the question that native builds with the model of this session, and name that model when you know it.

Ask again when you resume this phase in a new session, also when the plan has a mode line (`Mode: native since`, `Mode: subagents since`), and then recommend the mode of the latest one. When the request names the mode, leave the mode out and ask the rest: the reviewer's model, missing keys and the standing answer. After a compaction in the same session, ask nothing.

In native mode, read [native.md](native.md) and follow it. When the user picks subagents for a plan whose latest mode line says `native`, first do what "Change the mode" there says.

**Keys.** Before you ask, look for every key that a real-service check of the plan needs, by name, in the place where the project reads it. Use a command that only says whether the name has a value, such as `grep -qE "^(export )?NAME=[\"']?[^\"'#[:space:]]" .env` or `test -n "$(printenv NAME)"`. Never read or print the file or a value, and never ask the user to paste one into the chat. The question names each missing key and the file it belongs in.

**Standing answer.** The same question offers it, in both modes and both tiers, and recommends to turn it on: you take the option you recommend, log it and go on. Say that you still ask before a change to a goal or a non-goal, a weaker acceptance criterion, a change to money or access, live data, a step that cannot be undone, a push and a pull request, and that you still stop and ask when the re-review of the branch fixes reports a blocker or a major finding. When the user turns it on, read [standing-answer.md](standing-answer.md) and follow it. When the user turns it off and the plan says it is on, write `Standing answer: off, <date>` there and commit.

**New session, full tier only.** In the session that wrote the plan, put "continue in a new session" first in this question and recommend it: everything this session has read is paid for again on every turn, and the files hold all that this phase needs. When the user picks it, give this command with the absolute path filled in, and stop:

```
cd "<the checkout or worktree that holds the branch>" && claude "/craft:build execute"
```

On Antigravity, name the checkout and the request `execute` instead. The new session asks for the mode and the models. Do not offer it in a session that resumed the plan, or in the small tier.

**Models, on Claude Code.** Before you ask, run `printenv | grep -E '^(ANTHROPIC_DEFAULT_[A-Z]+_MODEL|CLAUDE_CODE_SUBAGENT_MODEL(_FORCE)?)='`. It prints model names only. An alias with no variable points to its standard Claude model. An alias of your own model family runs on your model, whatever its variable says. Put the model proposal into the same question, and do not write the choice into the plan.

- Builder: the alias whose model is the cheapest one of Sonnet class or stronger at agentic coding. Offer it only with the subagent-driven option, also when you recommend native.
- Reviewer of a task marked `complex`: the alias of the strongest Claude model you can place, normally `opus`. Reviewer of the other tasks: the alias the builder rule picks, in both modes. Propose `fable` only when the user asks for it.
- Show the model each proposed alias points to, with a one-line reason for each pick. The user may pick other aliases.
- When an alias points to a name you cannot place, say so and ask what it is. Never guess its class.
- When an alias points to a non-Claude model, say in the question that Claude Code supports only Claude models and that the gateway translates every tool call. Use such a model as builder only when the user picks it.
- When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`, every subagent runs on `CLAUDE_CODE_SUBAGENT_MODEL`. Say so and propose no models.

Antigravity offers no model choice: skip the models there.

## 2. The task loop, subagent-driven

Take the first unticked task of the plan. Tasks run one at a time, in plan order.

1. **Build.** Dispatch a builder with the block in section 3. The result is one commit for the task.
2. **Check.** Run the task's test command yourself and read the output. If it fails, start a fix round with the output.
3. **Review.** Dispatch a fresh reviewer on the task's commits.
4. **Fix.** Only when the review says `changes-required` or the check failed. The fix round carries every finding of that review, the minor ones too: a new builder dispatch with `FINDINGS`. Never resume or message an earlier builder: its whole context is paid for again on every turn. The fix is a follow-up commit. After it, go back to step 2. A task that has had no review yet then gets its first one, on all of its commits. Any other gets a re-review, which carries `FINDINGS` and whose `DIFF` covers only the fix commits. A fix round that a failed check or the debug skill starts counts too. After two fix rounds, stop and bring the open findings to the user. With the standing answer on, redesign the task first, as [standing-answer.md](standing-answer.md) says.
5. **Real-service checks.** Run each open check of the plan whose `After task` is this task, unless the user runs it or something it needs is missing. When it passes, write `passed, <date>` as its `Result`. When it fails, start a fix round as step 4 says, with its output as `FINDINGS`. A check that you do not run stays open: tell the user why, and go on.
6. **Tick.** Tick the task in the plan file and commit the tick. List each minor finding still open in the body of that commit, one line each, as the reviewer wrote it.

A task passes when the reviewer reports no blocker and no major finding. The minor findings of an approval start no fix round: they wait for phase 6, however cheap they are.

On resume, first find out whether the task is already built. Read the commits of the branch with `git log --stat <merge base with the base branch>..HEAD`, set aside those of ticked tasks, and compare the rest with the goal and the files of the task. When one of them does the task, go on at step 2. For uncommitted changes that an interrupted task left behind, ask the user whether to keep them.

## 3. Dispatch blocks

Dispatch a subagent in the named role with exactly this block. Pass paths, never file content. Every path is absolute. Model: the alias chosen at the gate. A build or a fix round uses the builder's alias. A review or a re-review uses the reviewer's alias for the task's complexity. When the gate proposed no models, pass none. Report a subagent's model only as the alias you dispatched: you cannot see which model ran.

```
Read the BRIEF file first, then every file in REFS in full, and follow the BRIEF. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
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
Read the BRIEF file first, then every file in REFS in full, and follow the BRIEF. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: reviewer
BRIEF: <briefs/reviewer.md, in this skill's folder>
WORKDIR: <the checkout or worktree that holds the branch>
SPEC: <the spec>
PLAN: <the plan>
TASK: <task id>
SCOPE: task
DIFF: <hash of the commit before the task>..<hash of the task's last commit>
REFS: <the references the task names, core.md first>
FINDINGS: <only in a re-review: the earlier finding lines, verbatim>
```

The briefs are [builder.md](../briefs/builder.md) and [reviewer.md](../briefs/reviewer.md). With a combined `spec-plan.md`, SPEC and PLAN are the same file. Both ends of a task's `DIFF` are commit hashes, never `HEAD` or a branch name: the run report reads the size of the task from that range later.

## 4. Act on the reports

Builder report:

| `STATUS` | Do this |
|---|---|
| `done` | Go on with step 2 of the loop. |
| `partial` | A working part is committed. Split the task as section 5 says, with `REMAINING` as the new task. |
| `blocked` | Read the reason. For a test that fails for an unexpected reason, use the debug skill, then give its root cause and regression test to a new builder as a fix round. For a plan that is wrong, follow section 5. |
| `needs-decision` | Ask the user. Write the decision into the task in the plan, commit it, and dispatch a new builder. With the standing answer on, decide and log it as [standing-answer.md](standing-answer.md) says. |

Reviewer report: one line per finding, then `REFS READ:`, then `VERDICT: approve` or `VERDICT: changes-required`.

- When `REFS READ` misses a file of `REFS`, the review is incomplete: dispatch one new reviewer with the same block, and join the findings of both. A blocker or a major finding in either means `changes-required`. When the second one misses a file too, go on and tell the user which file was skipped. This is not a fix round. A file that a builder skipped stops nothing, because the reviewer checks the same rules.
- The findings of a `changes-required` review go into step 4 of the loop, and the minor findings of an approval into step 6.
- When you disagree with a finding, or the builder disputes one in `DEVIATIONS`, tell the user the finding and both reasons. Never drop a finding silently.

In native mode, [native.md](native.md) says what follows the report of a part review.

A dispatch that fails because its model does not exist: tell the user and ask for another alias. When the gate proposed no models, ask for no alias: tell the user that `CLAUDE_CODE_SUBAGENT_MODEL` names that model. Do not retry on another model.

## 5. Stop conditions

- **The plan is wrong.** Stop, tell the user what does not hold, and propose the change to the plan. The changed plan passes its gate again. Do not improvise a design change. With the standing answer on, [standing-answer.md](standing-answer.md) says which changes you make yourself, without the gate.
- **The task is larger than planned**, in subagent mode: a builder says so. Commit the part that works, with the test suite green. In the plan, the task keeps what is built, and the rest becomes a new task directly after it, with the same number and the next letter (`Task 9b`), every line a task has, and a place in the same part. Give a check that needs the rest the new task as its `After task`. Commit the plan, then take the first part through steps 2 to 6. This needs no approval. When no working part can be cut off, stop and propose how to split the task, and write what the user chooses into the plan. With the standing answer on, decide the split and log it as [standing-answer.md](standing-answer.md) says.
- **The work outgrew its tier.** Stop and propose the higher tier.

When every task is ticked, go to phase 6. In a plan with a `Mode: native` line, a part whose `Review` is `open` or `changes-required` comes first: this phase has not ended.
