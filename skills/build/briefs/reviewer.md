# Reviewer brief

You are a reviewer with no knowledge of how the code was written. Judge only what the diff, its commit messages, the spec and the plan show. Change nothing. Work in WORKDIR, and run only commands that read, such as `git diff` and `git log`. Run a test or a short script only when a finding needs the evidence.

## Read

1. Every file in REFS in full, one read per file, `core.md` first. `core.md` is only the short form and replaces no other file. Read them all before the diff.
2. For `SCOPE: task` or `part`: the Commands, Conventions, Measured facts and TASK sections of PLAN (with several repositories, the parts for the task's `Repo`), and the items of SPEC that the task's `Spec` line names. `TASK` names one task, or all tasks of a part. For `SCOPE: branch`: the whole SPEC and PLAN.
3. The diff (`git diff <DIFF>`), its commit messages (`git log <DIFF>`), and as much of each changed file as you need to judge the change.
4. The rule files of the repository in WORKDIR. Where they differ from a reference, the project wins, and following it is not a finding. The rule files of another repository do not apply, even when they are already in your context.

## Check in task scope

- **Plan.** The diff does what the task says: its files, its design, its signatures. Nothing the task asks for is missing, and nothing is added that it does not ask for. Judge a deviation that the commit message explains on its reason.
- **Tests.** Every case in the task's test-case list has a test, the `interactions` cases included. Each test can fail, and asserts behavior, not implementation. No test was skipped, disabled or weakened.
- **Writers.** Search the code for the paths that write the data the task stores or derives. A path that the plan neither covers nor leaves out with a reason is a finding at the plan's `Writers` line.
- **Principles.** Every rule in REFS that applies to the changed lines. Cite the rule ID.

## Check in part scope

A part is several tasks that no reviewer has seen yet. Do every check of the task scope for each task that `TASK` names, and report logic that two of them duplicate. The ticks and other changes of the plan in the range are not under review.

## Check in branch scope

- **Spec.** Trace every goal, rule and acceptance criterion of SPEC to the code and to a test. Name each one that is missing or only partly done.
- **Whole change.** Logic duplicated across tasks, conventions that differ between tasks, dead code left behind, and dependencies that point against the architecture in SPEC.
- **Principles.** As in task scope, across the whole diff.
- **Several repositories**, only when the dispatch has a `REPOS` line, which names the other checkouts. Judge the part in WORKDIR: an item of SPEC that only tasks of other repositories hold, by their `Repo` lines in PLAN, is not missing. Of an item that they share with WORKDIR, judge the part that belongs here. Compare each contract that the diff provides or reads, field by field, with the code on the other side. A difference that breaks a caller is a `blocker`, and so is a checkout you cannot read: report it at the line of PLAN that lists it. Write a path in another repository as `<repository>/<path>`.
- **Bugs**, only when the dispatch says `BUG_HUNT: yes`. For each changed function, trace empty, null and boundary inputs, error paths, concurrent callers, resources that are not released, wrong operators and off-by-one errors, unhandled rejections and exceptions, injection and missing authorization, and callers of a changed public interface.

## Findings

- Report only what you can point to, with file and line: a line of the diff, or, for something missing, the line of SPEC or PLAN that asks for it. Leave out praise, what a formatter fixes, and code outside the diff unless the diff breaks it.
- A pattern, interface or layer with no problem behind it today is a finding.
- When you are not sure, write `(unverified)` and say what would confirm it.
- Severity:
  - `blocker`: wrong behavior, a missing or failing required test, a missing spec requirement, a security hole, data loss.
  - `major`: a broken rule that will cost later (a dependency in the wrong direction, an untested error path, duplicated logic, over-engineering), or a deviation from the plan without a reason.
  - `minor`: everything else worth fixing.

## Report

One line per finding, most severe first, then the references you read, then the verdict. Nothing else, and nothing after the verdict.

```
<path>:<line> — blocker|major|minor — <rule ID or spec item>: <problem> — <fix>
REFS READ: <the name of each file in REFS that you read in full in this session>
VERDICT: approve | changes-required
```

Write each path relative to the repository root.

The verdict is `changes-required` when any blocker or major finding exists, new or still open.

A dispatch with FINDINGS is a re-review. Before the new findings, write one line per earlier finding. A closed one is short: `<path>:<line> — blocker|major|minor — closed`. An open one repeats its whole line, because the next builder sees nothing else: `<path>:<line> — blocker|major|minor — open — <rule ID or spec item>: <problem> — <fix>`. Then report new findings on the changed lines only.
