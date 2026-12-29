---
name: finish-development-branch
description: Verifies, reviews, and finishes a development branch into a pull request using one comprehensive branch reviewer. Use when a feature or task branch is ready for whole-branch review, verification, and PR creation, standalone or from craft:build.
---

# finish-development-branch

Verify the whole branch with one comprehensive reviewer, fix findings in a single pass, and open a pull request after confirmation.

## Context and resume

Check whether the checkout is a git repository with `git rev-parse --is-inside-work-tree`. When it is not, follow "Non-git folder" below.

A caller (such as `craft:build` phase 6) may pass absolute paths for `SPEC`, `PLAN`, `REFS`, and `RUN_REPORT`. Pass `REFS` and run `RUN_REPORT` only when the caller gave those absolute paths. In standalone mode inside git, first run `git config --get "branch.$(git branch --show-current).craft-home"`; when it prints a path, detect files in that home checkout instead. Find added spec/plan files with `git diff --name-only --diff-filter=A -G'[Ss]tatus.*([Dd]raft|[Aa]pproved)' <default branch>...HEAD -- '*.md'`. A file with `### Task` headings is a craft plan; one without is a spec. When a craft plan exists and no caller passed it, hand off to `craft:build` (phase 6 when `Status: approved`, or resume when `Status: draft`) so preconditions, `REFS`, and `RUN_REPORT` apply. When only a spec exists, pass it as `SPEC` and omit `REFS` and `RUN_REPORT`. When neither exists, omit `SPEC`, `PLAN`, `REFS`, and `RUN_REPORT`.

**Resume a draft pull request.** When the branch already has a draft pull request (or a `WIP` title) whose description lists open real-service checks (each with what to do, expected output, and requirements), skip steps 1 to 4 and jump straight to step 5. Do not repeat the branch review or open a new pull request.

## Steps

1. **Full checks.** Run the project's full test suite, lint, and type check. All must pass before review. For an unexpected failure, use `craft:debug`.
2. **Single branch review.** Run `printenv CLAUDE_CODE_SUBAGENT_MODEL_FORCE CLAUDE_CODE_SUBAGENT_MODEL`. Dispatch one reviewer with the block below. Never run a second built-in code review alongside it.
   - Model (Claude Code): when `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`, omit `model`. Otherwise, if `CLAUDE_CODE_SUBAGENT_MODEL` is set, pass the session model's alias (or `opus` when the session runs on Haiku, Sonnet, or a non-Claude model) explicitly so `CLAUDE_CODE_SUBAGENT_MODEL` does not downgrade the review. When both are unset, omit `model` to inherit the session model (or pass `opus` when the session runs on Haiku or Sonnet). Always pass `effort: xhigh`. On Antigravity, omit both.
   - Failure handling: on `NO BRIEF`, stop and tell the user that settings block reads of the plugin folder. On an unknown model error, report the failing alias (or `CLAUDE_CODE_SUBAGENT_MODEL` when forced) and ask; never fall back silently. On an empty reply or missing `VERDICT:`, dispatch once more with the same block before stopping. When `REFS` was passed and `REFS READ` misses a file, dispatch once more with the same block and merge findings; after a second miss, continue and report the skipped file.
3. **Single fix round.** When `PLAN` exists in a git repository, read recorded minor findings from `git log --format=%B <merge-base>..HEAD -- "<PLAN>"` and drop any fixed by later commits. Fix all worthy branch-review findings and recorded minor findings together in one fix round, in severity order, one commit per fix or related group. Where behavior changes, work test first: run the failing test before writing the fix. Never drop a disputed finding silently; report it with your reasoning.
4. **Re-check and single re-review.** Re-run step 1 after fixes. When a blocker or major finding was among those fixed, dispatch the reviewer for one re-review with `FINDINGS` and a `DIFF` of the fix commits only (or `FILES:` without git). Report its minor findings without fixing them. If it still reports a blocker or major finding, stop and ask the user to choose: one more round of steps 3 and 4, accept the findings and continue, or stop here.
5. **Real-service checks** (only when `PLAN` has a `## Real-service checks` table). First set any passed check back to `open` when a later commit changed the behavior it tested, and commit the plan. Repeat that check after each fix here. Run every open check craft can run. Check required keys only by presence (`grep -qE "^(export )?NAME=[\"']?[^\"'#[:space:]]" .env` or `test -n "$(printenv NAME)"`); never read or print values. Write `passed, <date>` and commit. A failed check is a major finding with up to two fix rounds (steps 3 and 4); after two failed fixes, leave it `open` and report.
6. **Report.** Summarize what changed, the review verdict, every open finding with its reason (including unfixed minors), and any open or waived checks. When `RUN_REPORT` and `PLAN` were passed, run `python3 "<RUN_REPORT>" "<PLAN>"` and print its output verbatim (or show why it failed; never estimate).
7. **Confirm push and PR.** Ask before pushing and before opening the pull request (one question may cover both). While a check is open, name each open check, state the PR opens as a draft (or starts with `WIP` where drafts are unavailable), offer to waive checks (`waived, <date>`), and note that approving the draft covers marking it ready once the last open check passes. Never merge.
8. **Open or finish the pull request.** Follow the repository's pull-request template, `CONTRIBUTING`, commit lint, and rule files first. Otherwise use a Conventional Commits title and a body stating what changed and why, a link to `SPEC` if present, the exact test commands run, and what a reviewer should inspect first. While a check is open, open as a draft and list open checks first with what to do, expected output, and requirements. To turn a draft ready after the last open check passes, run `git fetch` and `git log --stat <remote>/<branch>..HEAD`; if any commit changes more than the plan, ask to push first (keeping the PR a draft if declined). Then update check results in the description, mark ready, and ask to push any remaining plan commits. Give the user the PR link, suggest starting a fresh session for the next task, and stop.

## Dispatch block

Every path is absolute. Both ends of `DIFF` are commit hashes, never `HEAD` or a branch name. Always keep `FINDINGS` as the last field.

```
Read the BRIEF file first, then every file in REFS in full (when given), and follow the BRIEF. If you cannot read the BRIEF, reply `NO BRIEF: <reason>` and stop.
ROLE: reviewer
BRIEF: <absolute path of briefs/branch-reviewer.md in this skill's folder>
WORKDIR: <absolute path of the checkout holding the branch>
SPEC: <absolute path of the spec, or omit>
PLAN: <absolute path of the plan, or omit>
SCOPE: branch
DIFF: <merge-base commit hash>..<branch last commit hash>
FILES: <only outside git, instead of DIFF: comma-separated relative paths of changed files>
REPOS: <only with several repositories: name and absolute checkout path of every other repository>
REFS: <only when passed by caller: core.md first, then every reference named>
FINDINGS: <only in a re-review, always last: earlier finding lines verbatim>
```

The brief is [briefs/branch-reviewer.md](briefs/branch-reviewer.md).

## Multi-repo branches

When `PLAN` has a `## Repositories` table:

- Verify every checkout exists and is on the work's branch (`git worktree list` if needed; ask if blocked or missing `/add-dir`).
- Run steps 1 to 4 per repository in its own checkout, except read recorded minor findings once in the home checkout (`git log --format=%B <merge-base>..HEAD -- "<PLAN>"`) and fix each one in the repository it names. Dispatch one branch reviewer per repository in parallel, passing `REPOS:` with every other repository's name and absolute path. If a reviewer cannot read another checkout, get access and re-dispatch with the full branch `DIFF`.
- Send any re-review to the repository that received the fix commits. Run shared real-service checks once after fixes in all covered repositories, and run `RUN_REPORT` once on the home plan.
- Ask once for all pushes and PRs, naming every branch. Open PRs in merge order, each stating the merge order and linking the others (updating earlier PR descriptions once all are open). Only repositories with open checks open as drafts.

## Non-git folder

When `WORKDIR` is not a git repository, skip merge-base lookups, commits, step 7, and step 8. Pass `FILES:` instead of `DIFF:` in the dispatch block, fix findings in place, re-run step 1, and finish with step 6 (noting that git diff and `run_report` sizes are unavailable).

## Harness actions

- **Dispatch reviewer.** Claude Code: `Agent` tool with `subagent_type: craft:reviewer`, `model` and `effort` as step 2 states. Antigravity: `invoke_subagent` with type `research` (session model runs).
- **Ask the user.** Use `AskUserQuestion` (Claude Code) or `ask_question` (Antigravity); without one, give numbered options.
