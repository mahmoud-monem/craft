# Native mode

This session builds the plan itself, part by part, and a fresh reviewer checks each part. It replaces section 2 of [phase 5](5-execute.md); the other sections of phase 5 still apply.

## Start

Do this once in a session, after the mode gate and before the first task or review.

1. When the plan has no `## Parts` section, group its unticked tasks before `## Tasks` with columns `Part`, `Tasks`, `What works after it`, `Review`. A part is a group of consecutive tasks of one repository, at most eight, after which something works on its own. Up to three tasks are one part unless they span several repositories. `Review` is `open`, or `none` when there is one part. Commit and tell the user in one line how you grouped.
2. With more than one part, a `none` row holding an unticked task gets `open`. Unticked tasks in an `approved` or `accepted` row move into a new row below it with the next free number and `open`, leaving ticked tasks in the old row. When the plan has no `Mode: native` line yet, set `none` on rows without unticked tasks.
3. Run `date -u +%Y-%m-%dT%H:%M:%SZ` in a command of its own.
4. Write `Mode: native since <that time>` below the `## Parts` table, after a blank line and any existing mode lines. Type the timestamp yourself (never generate the line via shell substitution): `run_report` finds this session by that text.
5. Commit the plan (skip commits outside git).

## The task loop

Read [builder.md](../briefs/builder.md) once. For each task, follow its "Before you write", "The loop", and "Rules" yourself, without its report block. Its `REFS` are the references the task names, `core.md` first. Where the brief reports `blocked` or `needs-decision`, follow sections 4 and 5 of phase 5 yourself.

Take the first unticked task in plan order once every earlier reviewed part is `approved` or `accepted`.

1. **Build.** Test first, ending in one commit for the task.
2. **Real-service checks.** Run them as step 5 of section 2 of phase 5 says. Fix a failed one yourself in a follow-up commit; after two failed fixes, stop and ask the user.
3. **Tick.** Tick the task in the plan and commit the tick.
4. When it was the last task of its part, end the part.

## The end of a part

1. Run the full test suite, lint, and type check from the plan. All must pass before review.
2. A part whose `Review` is `none` skips part review: in a one-part plan, the branch review in phase 6 is its review.
3. Dispatch a fresh reviewer using the automatic model and effort rule of [phase 5](5-execute.md): `opus` / `high` when the part includes a `complex` task, otherwise `sonnet` / `medium` (omit `model` when `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`; omit both on Antigravity). Outside git, pass `FILES:` instead of `DIFF:`.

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
DIFF: <hash of commit before the first of these tasks>..<hash of the part's last commit>
FILES: <only outside git, instead of DIFF: comma-separated relative paths>
REFS: <core.md first, then every reference these tasks name>
FINDINGS: <only in a re-review, always last: earlier finding lines verbatim>
```

Native mode built the tasks committed after the first `Mode: native` line, or after the first `Mode: native` line below the latest `Mode: subagents` line. Find hashes with `git log`; never write `HEAD`.

## Record and fix

Each change of a part's `Review` cell is one commit of the plan:

| When | Cell | Body of that commit |
|---|---|---|
| review says `approve` | `approved, <date>` | every open minor finding verbatim, for phase 6 |
| review says `changes-required` | `changes-required, round <n>` | every open finding verbatim |
| user accepts open findings | `accepted, <date>` | every open finding verbatim |

An `accepted` part counts as reviewed wherever a rule asks for `approved`. `<n>` starts at 1 after the first review and increments after each re-review that asks for changes.

After `changes-required`, fix blocker and major findings yourself (test first where behavior changes) in follow-up commits; minors wait for phase 6. Re-run step 1 of "The end of a part", then dispatch a re-review with `FINDINGS` and `DIFF` covering only fix commits (or `FILES:` outside git).

A part gets two fix rounds. At `round 3`, stop and bring the open findings to the user.

## Change the mode

- **To subagents.** End the in-progress part on tasks built so far and take it to `approved` or `accepted` (a `none` part waits for branch review). Set remaining `open` cells to `none`, add `Mode: subagents since <time>` using steps 3 and 4 of "Start", commit, and continue with section 2 of phase 5.
- **To native.** Follow "Start". Part review covers only tasks built in native mode.

## After a compaction, or in a new session

State lives only in the plan and git. Re-read this file, [builder.md](../briefs/builder.md), `## Parts`, and the next unticked task before continuing. After a compaction, do not re-ask the mode or add a new start line.

- End the first part whose tasks are all ticked and whose cell is `open`.
- At `changes-required`, read open findings from the commit that set the cell. At `round 3`, stop and ask the user before fixing anything. Otherwise fix what no later commit fixed and dispatch a re-review.
- Check if an unticked task is already committed as section 2 of phase 5 says.
