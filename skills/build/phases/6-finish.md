# Phase 6 — Finish

Prove the whole branch is right, then hand it to the user as a pull request.

When the plan says the standing answer is on and this session has not asked about it, ask again before you start, as the paragraph "Standing answer" in section 1 of [phase 5](5-execute.md) says; until the user turns it on, it is off.

When the plan has a `Mode: native` line and a part whose `Review` is `open` or `changes-required`, this phase does not start yet, also when the request named it: go back to [phase 5](5-execute.md) first.

## Steps

1. Run the full test suite, the lint and the type check. All must pass. For a failure with an unexpected cause, use the debug skill.
2. Fix the recorded minor findings. Read them from the commits of the plan with `git log --format=%B <merge base with the default branch>..HEAD -- <the plan file>`. Leave out the ones that a later commit has fixed; when none are left, go to step 3. Fix the cheap ones together, in one commit, and run step 1 again. In subagent-driven mode, dispatch a new builder with the block of [phase 5](5-execute.md), section 3: `TASK` is the ids of their tasks, `REFS` is `core.md` and then every reference those tasks name, and `FINDINGS` is their lines. Otherwise fix them yourself. They need no review of their own, because the branch review comes next.
3. Review the whole branch:
   - Dispatch a reviewer in branch scope with the block below. It checks the branch against the spec and the references. Model: the session's own. Effort: `xhigh`. Name both where the harness lets a dispatch choose. When its `REFS READ` line misses a file of `REFS`, do what section 4 of [phase 5](5-execute.md) says. All of this holds for the re-review in step 6 too.
   - When the harness has a built-in code review, run it on the branch at the same time, for correctness bugs, and set `BUG_HUNT: no`. Without one, set `BUG_HUNT: yes`.
4. Merge the results into one list without duplicates, most severe first.
5. Fix every finding worth fixing in one fix round, in severity order, one commit per fix or per group of related fixes. Where behavior changes, work test first as in phase 5: run the failing test and read its output before you write the fix. When you disagree with a finding, give the user the finding and your reasoning; never drop it silently.
6. Run step 1 again after the fixes. When a blocker or a major finding was among those you fixed, dispatch the reviewer for one re-review, in branch scope, with `FINDINGS` and a `DIFF` of the fix commits only. Report its minor findings and do not fix them. When it still reports a blocker or a major finding, open or new, fix nothing more, also with the standing answer on: give the user those findings and ask which of three: one more round of steps 5 and 6, accept them and go on with step 7, or stop here.
7. First set a passed check back to `open` when a commit made after its result was written changes the behavior that it tried, such as the text of a prompt, and commit the plan: the tests use a fake for that behavior and stay green. Do this again after each fix of this step. Then run every open real-service check of the plan, except one that the user runs or that lacks something it needs. Look for a key only as section 1 of [phase 5](5-execute.md) says. When a check passes, write `passed, <date>` as its `Result` and commit the plan. A failed check is a major finding, and each check has two fixes of its own, whatever steps 5 and 6 have used: fix it as step 5 says, run step 1, re-review the fix as step 6 says, and run the check again. A blocker or a major finding in the re-review of the first fix uses up the second one: fix it without asking. In the re-review of the second fix it leads to the three options of step 6. When the check still fails after two fixes, stop, bring it to the user and leave it `open`.
8. Report to the user: what was built, the tasks, the review result, every finding left open with its reason, the recorded minor ones included, every row of `Decisions taken`, every open or waived check, and the run numbers. For the numbers, run `python3 <this skill's folder>/scripts/run_report "<plan file>"` and show its output as it is. When it gives no numbers, show its reason, or why it did not start, and go on. Never estimate a number.
9. Ask before pushing, and ask before opening the pull request. One question may cover both. While a check is open, the question also names each open check, says that the pull request opens as a draft, offers to waive a check, and says that approving the draft covers marking it ready once the last open check passes. For a waived check, write `waived, <date>` as its `Result` and commit the plan. Never merge: the user merges.
10. Open the pull request by the repository's own rules first: the pull-request template, CONTRIBUTING, the commit lint, the branch naming, and the project's rule files. Where they are silent, follow [git-github.md](../references/git-github.md).
11. Give the user the pull-request link and stop.

## Dispatch block

```
Read the BRIEF file first, then every file in REFS in full, and follow the BRIEF. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: reviewer
BRIEF: <briefs/reviewer.md, in this skill's folder>
WORKDIR: <the checkout or worktree that holds the branch>
SPEC: <the spec>
PLAN: <the plan>
SCOPE: branch
DIFF: <hash of the merge base with the default branch>..<hash of the branch's last commit>
BUG_HUNT: yes | no
REFS: <core.md first, then every reference the plan names>
FINDINGS: <only in a re-review: the earlier finding lines, verbatim>
```

Every path is absolute. Both ends of every `DIFF` are commit hashes, never `HEAD` or a branch name: the run report reads sizes from that range.

The brief is [reviewer.md](../briefs/reviewer.md).

## Pull request

- Title: the repository's convention, otherwise the Conventional Commits form of the change.
- Description: what changed and why, a link to the spec, how it was tested with the commands that were run, and anything the reviewer should look at first.
- Keep it to this branch's change. Unrelated fixes found on the way go into a separate branch or an issue.
- While a check is open, open the pull request as a draft, and put the open checks first in the description, each with what to do, what must come out and what it needs. Where the repository has no draft pull requests, start the title with `WIP` instead. A check that is opened again while the draft exists joins that list.
- Write the result of each check of a draft into the plan, and commit it, as soon as the check passes. When a check fails, fix the branch. The approval of the draft covers no push: ask before each one.
- A draft turns ready only when the remote branch has every fix. After the last open check passes, run `git fetch`, then `git log --stat <remote>/<branch>..HEAD`. When a commit there changes more than the plan, ask for the push first, and go on only once it is pushed. When the user declines, the pull request stays a draft and its description stays as it is.
- Then write the results into the description, mark the pull request ready, tell the user, and only then ask for the push of the plan commits that are left.

## Rules

- The approval of the plan does not cover a push or a pull request. Ask for each, as step 9 says.
- A red check is not finished work. Do not open the pull request with a failing test, lint or type check unless the user decides to.
- Do not start new work in this phase. A new requirement is a new task: propose it and wait.
