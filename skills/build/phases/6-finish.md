# Phase 6 — Finish

Prove the whole branch is right, then hand it to the user as a pull request.

## Steps

1. Run the full test suite, the lint and the type check. All must pass. For a failure with an unexpected cause, use the debug skill.
2. Fix the recorded minor findings. Read them from the tick commits with `git log --format=%B <merge base with the default branch>..HEAD -- <the plan file>`. Leave out the ones that a later commit has fixed; when none are left, go to step 3. Fix the cheap ones together, in one commit, and run step 1 again. In subagent-driven mode, dispatch a new builder with the block of [phase 5](5-execute.md), section 3: `TASK` is the ids of their tasks, `REFS` is `core.md` and then every reference those tasks name, and `FINDINGS` is their lines. Otherwise fix them yourself. They need no review of their own, because the branch review comes next.
3. Review the whole branch:
   - Dispatch a reviewer in branch scope with the block below. It checks the branch against the spec and the references. Model: the session's own. Name it where the harness lets a dispatch choose. Effort: `xhigh`, here and in step 6. When its `REFS READ` line misses a file of `REFS`, dispatch one new reviewer. When that one misses a file too, accept its review and tell the user which file was skipped.
   - When the harness has a built-in code review, run it on the branch at the same time, for correctness bugs, and set `BUG_HUNT: no`. Without one, set `BUG_HUNT: yes`.
4. Merge the results into one list without duplicates, most severe first.
5. Fix the findings in severity order, one commit per fix or per group of related fixes. Where behavior changes, work test first as in phase 5: run the failing test and read its output before you write the fix. When you disagree with a finding, give the user the finding and your reasoning; never drop it silently.
6. Run step 1 again after the fixes. When a fix closed a blocker or a major finding, dispatch the reviewer once more, in branch scope, with `FINDINGS` and a `DIFF` of the fix commits only.
7. Report to the user: what was built, the tasks, the review result, and every finding left open with its reason, the recorded minor ones included.
8. Ask before pushing, and ask before opening the pull request. One question may cover both. Never merge: the user merges.
9. Open the pull request by the repository's own rules first: the pull-request template, CONTRIBUTING, the commit lint, the branch naming, and the project's rule files. Where they are silent, follow [git-github.md](../references/git-github.md).
10. Give the user the pull-request link and stop.

## Dispatch block

```
Read the BRIEF file first, then every file in REFS in full, and follow the BRIEF. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: reviewer
BRIEF: <briefs/reviewer.md, in this skill's folder>
WORKDIR: <the checkout or worktree that holds the branch>
SPEC: <the spec>
PLAN: <the plan>
SCOPE: branch
DIFF: <merge base with the default branch>..HEAD
BUG_HUNT: yes | no
REFS: <core.md first, then every reference the plan names>
FINDINGS: <only in a re-review: the earlier finding lines, verbatim>
```

Every path is absolute.

The brief is [reviewer.md](../briefs/reviewer.md).

## Pull request

- Title: the repository's convention, otherwise the Conventional Commits form of the change.
- Description: what changed and why, a link to the spec, how it was tested with the commands that were run, and anything the reviewer should look at first.
- Keep it to this branch's change. Unrelated fixes found on the way go into a separate branch or an issue.

## Rules

- The approval of the plan does not cover a push or a pull request. Ask for each, as step 8 says.
- A red check is not finished work. Do not open the pull request with a failing test, lint or type check unless the user decides to.
- Do not start new work in this phase. A new requirement is a new task: propose it and wait.
