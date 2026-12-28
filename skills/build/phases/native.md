# Native mode

This session builds the plan itself, part by part, and a fresh reviewer checks each part. It takes the place of section 2 of [phase 5](5-execute.md). The other sections of phase 5 hold here too.

## Start

Do this once in a session, after the mode question and before the first task or review.

1. When the plan has no `## Parts` section, group its unticked tasks: add the section before the tasks, with the columns Part, Tasks, What works after it, Review. A part is a group of consecutive tasks of one repository, at most eight, after which something works on its own. Up to three tasks are one part, unless they span several repositories. `Review` is `open`, or `none` when there is one part. Commit, and tell the user in one line how you grouped. This needs no approval.
2. With more than one part, a `none` row that holds an unticked task gets `open`. The unticked tasks of an `approved` or `accepted` row move into a new row directly below it, with the next free number and `open`; the old row keeps its ticked tasks and its cell, so that each part has one first review. When the plan has no `Mode: native` line yet, its ticked tasks had their own reviews: set `none` in each row without an unticked task.
3. Run `date -u +%Y-%m-%dT%H:%M:%SZ` in a command of its own.
4. Then write the line `Mode: native since <that time>` below the `## Parts` table, after a blank line and after the mode lines that are there. Type the time into the line yourself, and never let a command build it: the run report finds this session by that text.
5. Commit the plan.

## The task loop

Read [builder.md](../briefs/builder.md) once. For each task, follow its "Before you write", "The loop" and "Rules" yourself, without its report and without its size limit: a native task is not split for its size. Its REFS are the references the task names, `core.md` first. Where the brief reports `blocked` or `needs-decision`, do what sections 4 and 5 of phase 5 say for that case, and where they dispatch a builder, do that work yourself.

Take the first unticked task, in plan order, once every earlier part with a review is `approved` or `accepted`.

1. **Build.** Test first, ending in one commit for the task.
2. **Real-service checks.** Run them as step 5 of section 2 of phase 5 says. Fix a failed one yourself, in a follow-up commit. After two failed fixes, do what step 4 there says after two fix rounds.
3. **Tick.** Tick the task in the plan and commit the tick.
4. When it was the last task of its part, end the part.

## The end of a part

1. Run the full test suite, the lint and the type check of the plan. All pass before the review.
2. A part whose `Review` is `none` has no review here: in a plan with one part, the branch review of phase 6 is its review.
3. Dispatch a fresh reviewer with this block. Its model is the reviewer's alias for `complex` tasks when the part holds one, otherwise the other one.

```
Read the BRIEF file first, then every file in REFS in full, and follow the BRIEF. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: reviewer
BRIEF: <briefs/reviewer.md, in this skill's folder>
WORKDIR: <the checkout or worktree that holds the branch>
SPEC: <the spec>
PLAN: <the plan>
TASK: <the ids of the part's tasks that native mode built, with commas>
SCOPE: part
PART: <number>
DIFF: <hash of the commit before the first of these tasks>..<hash of the part's last commit>
REFS: <core.md first, then every reference these tasks name>
FINDINGS: <only in a re-review: the earlier finding lines, verbatim>
```

Native mode built the tasks committed after the first `Mode: native` line of the plan, or, when the plan has a `Mode: subagents` line, after the first `Mode: native` line below the latest one. Find the hashes with `git log`, and never write `HEAD`.

## Record and fix

The `Review` cell of the part is its state. Each change of it is one commit of the plan.

| When | Cell | Body of that commit |
|---|---|---|
| the review says `approve` | `approved, <date>` | every minor finding of the part still open, as the reviewer wrote it, for phase 6 |
| the review says `changes-required` | `changes-required, round <n>` | every open finding, verbatim |
| the user accepts the open findings | `accepted, <date>` | every finding still open, verbatim |

An `accepted` part counts as reviewed, wherever a rule asks for `approved`.

`<n>` is 1 after the first review, and one more after each re-review that asks for changes again.

After `changes-required`, fix the blocker and major findings yourself, test first where behavior changes, in follow-up commits. Minor findings wait for phase 6. Run step 1 of "The end of a part" again, then dispatch a re-review: the same block, with `FINDINGS`, and with a `DIFF` of the fix commits only.

A part gets two fix rounds. At `round 3`, stop and bring the open findings to the user. With the standing answer on, the part gets one redesign first, as [standing-answer.md](standing-answer.md) does for a task, and then stops at `round 5`.

## Change the mode

- **To subagents.** First end the part in progress on the tasks built so far, and take it to `approved` or `accepted`; a `none` part is left to the branch review. Then set each remaining `open` cell to `none`, write the line `Mode: subagents since <time>` below the mode lines, with the time taken as in steps 3 and 4 of "Start", commit, and go on with section 2 of phase 5.
- **To native.** Do the steps of "Start". The review of a part covers only the tasks that native mode builds.

## After a compaction, or in a new session

The state is in the plan and in git only. Read this file, [builder.md](../briefs/builder.md), the `## Parts` table and the next unticked task again before you go on. After a compaction, do not ask for the mode again, and write no new start line.

- The first part whose tasks are all ticked and whose cell is `open` gets its end now.
- At `changes-required`, the open findings are in the body of the commit that set the cell. A part has stopped at `round 3` without a redesign, and at `round 5` after one: fix nothing first, and do what "Record and fix" says for the stop. At any other round, fix what no later commit has fixed, then ask for the re-review.
- A task without a tick may be built already: find out as section 2 of phase 5 says, and go on with its checks and its tick.
