# Standing answer

Read this when the user turns the standing answer on at the mode question of phase 5. With it on, you take the option you recommend, log it and go on. The gates of phases 1 to 4 and the mode question stay as they are.

## Turn it on

Add this section to the plan, before its tasks, or set the line that is there to `Standing answer: on, <today's date>`. Commit it. With a combined file, it goes into that file.

```
## Decisions taken
Standing answer: on, <date>
| Id | Task | Question | Choice and reason | Other options |
|---|---|---|---|---|
```

That line is the state. Read it when you are not sure that the answer is still on.

## Decide or ask

Decide by your own recommendation:

- a decision that a builder asks for;
- a change to the plan;
- a rule of the spec that is missing or wrong, when an approved goal or acceptance criterion needs the change.

Still ask the user before you:

- add, drop or change a goal or a non-goal, or weaken an acceptance criterion;
- change how money moves, or who may do or see what;
- touch live data, or do something that cannot be undone;
- push, or open a pull request;
- go on after [phase 6](6-finish.md) stops with its three options: one more round, accept the findings, or stop.

The second list wins over the first. A rule that the spec does not state can still change how money moves. When it is not clear on which side a decision falls, ask.

## Log each decision

One decision is one commit. It holds:

- the change to the plan or the spec, where the builder reads it: the task, Measured facts or the rule;
- one row under Decisions taken: an id (`D1`, `D2`), the task, the question, the choice with its reason, and the other options.

A decision answers one question: behaviors that could be chosen apart are separate decisions, also when one contradiction or one report holds them. A plan or a spec that you change this way keeps `Status: approved` and does not pass its gate again.

Then go on where you stopped. After a `needs-decision`, dispatch a new builder.

## Redesign a stuck task or part

When two fix rounds on a task, or on a part in native mode, have failed, do not patch a third time:

1. Measure the facts behind the open findings, as step 2 of [4-plan.md](4-plan.md) says, and add them under Measured facts.
2. Write a simpler design for the task into the plan, in place of the old one; for a part, into each of its tasks whose code or design an open finding concerns. The second list above holds for it too.
3. Log it as a decision whose question starts with `Redesign`, with `part <number>` as the task of a part, and commit.
4. Start a fix round with the open findings as `FINDINGS`; in native mode, fix them yourself, as [native.md](native.md) says. The task or the part gets two more fix rounds. The `round` of a part counts on, so it stops at `round 5`.

A task or a part gets one redesign, and a `Redesign` row with its id shows that it had it. When it still fails, stop and bring the open findings to the user.
