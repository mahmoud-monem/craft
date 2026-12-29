---
name: build
description: Runs a substantial coding task through a gated workflow (discovery, design, spec, plan with plan review, test-first execution, and whole-branch finish). Use for multi-file, cross-component, or ambiguous features and refactors; handle small edits and routine cleanups directly without this skill.
---

# build

Take a substantial coding task from discovery to a reviewed pull request, scaling tasks to the spec's complexity.

## 1. Resume or start

State lives in files. First check `git rev-parse --is-inside-work-tree`. Outside git, skip branch checks and start at phase 1 (following "Non-git folder" below). Otherwise run `git config --get "branch.$(git branch --show-current).craft-home"`. When it prints a path, this branch's home is that checkout: do the check below there and resume there. A new request stays in the checkout where the session started. When that path does not exist or is on another branch, ask where the work lives. Check in this order:

1. The request names a phase (`discovery`, `design`, `spec`, `plan`, `execute`, `finish`): enter at that phase and read its file. Find the spec and plan as step 2 says.
2. The current branch adds a spec, a plan, or a legacy combined file that the default branch does not have. Find them by content: `git diff --name-only --diff-filter=A -G'[Ss]tatus.*([Dd]raft|[Aa]pproved)' <default branch>...HEAD -- '*.md'`, and keep files whose header holds that status. A file with `### Task` headings is the plan when its header names its spec, otherwise a legacy combined file (both spec and plan). A file without `### Task` headings is the spec. Ignore any legacy `Standing answer:` line in an existing plan. When the request is not about that work, ask whether to resume it or start new work. Otherwise resume at the first line that fits:
   - a file whose status is draft: the gate of that file, in the phase that wrote it. When its header says `Plan review: open`, or a draft plan or combined file has no `Plan review:` line, run step 8 of [phases/4-plan.md](phases/4-plan.md) before that gate;
   - an approved spec without a plan: phase 4;
   - a plan with a `Mode: native` line and a part whose tasks are all ticked and whose `Review` is `open` or `changes-required`: phase 5 (name the part waiting for review);
   - a plan with unticked tasks: phase 5 (name the next task);
   - every task ticked and no pull request for the branch, or a draft/`WIP` pull request whose description lists open real-service checks: phase 6 (which hands off to `craft:finish-development-branch`).
3. Otherwise, and always on the default branch: start at phase 1.

## 2. Rules in every phase

- **Project conventions win.** Where a project rule file or an established convention differs from a plugin reference, follow the project. Read every file you edit and one neighbor before writing.
- **Gates.** A gate passes only on the user's explicit approval. A question, comment, or silence is not approval. A change request loops inside the same phase. Never skip a phase.
- **Gates on a file.** Commit a spec or plan with `Status: draft` before its gate. On approval, set `Status: approved` and commit.
- **Questions.** Ask in batches of at most four. Each question gives options, with the recommended one first and its reason.
- **Tests.** Never skip, disable, or weaken a test to get green. Never report a result without running the command in the same step and reading its output.
- **Unexpected failure.** For a test failing for an unexpected reason, use `craft:debug`.
- **Debug handover.** A fix handed over by `craft:debug` starts with the regression test that skill names.
- **Git.** Never push or force-push without explicit confirmation. Never merge.
- **Branch.** Work on a dedicated branch, one branch per spec. Ask first: a new worktree, or the current checkout? Recommend a worktree when the current checkout has uncommitted work. Put a new worktree where the repository keeps worktrees, otherwise in a git-ignored folder inside the repository (add it to `.git/info/exclude` if needed). Branch from the default branch updated from remote unless the user names another base. Name it by repository convention, otherwise `<type>/<slug>` (`feat`, `fix`, `refactor`, `chore`, `docs`). Do all later work in that checkout.
- **Several repositories.** When a change needs commits in more than one repository, or the plan has a `## Repositories` table, also read [phases/multi-repo.md](phases/multi-repo.md) before creating a branch. Where it differs, it wins.
- **Non-git folder.** When the working folder is not a git repository, skip branch creation, `git commit`, `git log`, push, and pull-request steps across phases 3 to 6, and pass `FILES:` instead of `DIFF:` to reviewers.
- **Scope.** Build what was agreed. Report problems found outside the task; fix them only when the user agrees.
- **Dispatch.** A subagent replying `NO BRIEF` could not read plugin files: stop and tell the user that permission settings block plugin reads (see README). On an empty reply or one missing `STATUS:`/`VERDICT:`, dispatch once more with the same block before stopping and reporting to the user.

## 3. Phases

Six phases, in order. Read a phase file when you enter that phase, not earlier. Start your first reply in each phase with `Phase N — <name>`.

| Phase | File | Ends with |
|---|---|---|
| 1 Discovery | [phases/1-discovery.md](phases/1-discovery.md) | No open business question |
| 2 Design | [phases/2-design.md](phases/2-design.md) | Design report. **Gate.** |
| 3 Spec | [phases/3-spec.md](phases/3-spec.md) | Committed spec. **Gate.** |
| 4 Plan | [phases/4-plan.md](phases/4-plan.md) | Reviewed and committed plan. **Gate.** |
| 5 Execute | [phases/5-execute.md](phases/5-execute.md) | Mode choice (**gate**), then every task ticked and, in native mode, every part reviewed |
| 6 Finish | [phases/6-finish.md](phases/6-finish.md) | Handoff to `craft:finish-development-branch` |

## 4. Harness actions

- **Dispatch a subagent.** Claude Code: `Agent` tool with `subagent_type` `craft:scout`, `craft:builder`, or `craft:reviewer`, passing the `model` and `effort` the phase names (or omitting `model` when forced or inheriting). Antigravity: `invoke_subagent`, type `research` for scout and reviewer, `self` for builder (session model runs; omit `model` and `effort`).
- **Ask the user.** Use `AskUserQuestion` (Claude Code) or `ask_question` (Antigravity); without one, give numbered options.

## 5. References

Principle, stack, and SDK files live under `references/`. `core.md` is read by every builder and reviewer. Read any other file only when a phase file or plan task names it. Stack and SDK files apply only when the project's dependency manifest lists that stack.
