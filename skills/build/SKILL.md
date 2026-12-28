---
name: build
description: Runs a coding task through the craft workflow. Use for a feature, code change, refactor or new tests; bugs to diagnose use the debug skill. Proposes a tier (trivial, small, full) and runs its flow with approval gates, up to spec, plan, test-first execution, review and pull request.
---

# build

Run a coding task at the weight it deserves: trivial, small or full.

## 1. Resume or start

State lives in files. First run `git config --get "branch.$(git branch --show-current).craft-home"`. When it prints a path, this branch belongs to work whose home is that checkout: do the check below there, and resume there. A new request stays in the checkout where the session started. When that path does not exist or is on another branch, ask the user where the work lives. Check in this order:

1. The request names a phase (`discovery`, `design`, `spec`, `plan`, `execute`, `finish`): enter at that phase and read its file. Find the spec and the plan it needs as step 2 says.
2. The current branch adds a spec, a plan or a combined file that the default branch does not have. Find them by content, whatever their names are: `git diff --name-only --diff-filter=A -G'[Ss]tatus.*([Dd]raft|[Aa]pproved)' <default branch>...HEAD -- '*.md'`, and keep the files whose header holds that status, as text, a table row or front matter. A file with `### Task` headings is the plan when its header names its spec, and otherwise a combined file, both spec and plan. A file without `### Task` headings is the spec. When the request is not about that work, ask whether to resume it or to start the new request. Otherwise resume at the first line that fits:
   - a file whose status is draft: the gate of that file, in the phase that wrote it. When its header says `Plan review: open`, do step 8 of [phases/4-plan.md](phases/4-plan.md) before that gate. A missing line counts as `open` in a plan, and in a combined file with a `complex` task;
   - a spec without a plan: phase 4;
   - a plan with unticked tasks: phase 5. Tell the user which task is next;
   - a plan with a `Mode: native` line and a part whose `Review` is `open` or `changes-required`, also when every task is ticked: phase 5. Say which part waits for its review;
   - every task ticked and no pull request for the branch: phase 6;
   - every task ticked, the pull request of the branch is a draft or its title starts with `WIP`, and its description holds the list of checks that phase 6 puts first in a draft, each with what to do, what must come out and what it needs (a mention of a check is not enough): phase 6, step 7. That step first opens a passed check again when a later commit changed what it tried. Run the open checks there. Once the last open one passes, finish the draft as the "Pull request" section of `6-finish.md` says. When step 7 leaves none open, run none and finish the draft at once. In both cases a fix that is not on the remote yet is pushed first, after you ask; until then the draft stays a draft. Do not repeat the branch review. Do not open a new pull request.
3. Otherwise, and always on the default branch: pick a tier.

## 2. Pick the tier

Before any edit, propose one tier with a one-line reason. Wait for the user to confirm it or name another. The proposal is the whole reply: ask no other question and show no design until the tier is confirmed.

| Tier | When | Flow |
|---|---|---|
| trivial | At most 2 files and no design decision | Section 4 |
| small | One component (in each repository), at most 3 tasks in total. Several repositories only when none depends on an interface that another one changes | [phases/small.md](phases/small.md) |
| full | Anything larger, or anything ambiguous | Section 5 |

- You may read code to size the task. Edit nothing before the tier is confirmed.
- A design decision is any choice the request leaves open about structure, data shape, validation or errors. A task with one is not trivial.
- Between two tiers, propose the higher one and say what would make the lower one enough.
- When the work proves larger than its tier, stop and propose the higher tier. Do not finish it in the lower one.
- A fix handed over by the debug skill is trivial or small, and its first test is the regression test that skill names.

Write the proposal like this: "Tier: small. One component (the invoice exporter), two tasks. Confirm, or name another tier."

## 3. Rules in every tier

- **Project conventions win.** Where a project rule file or an established convention differs from a plugin reference, follow the project. Read the file you edit and one neighbor before you write.
- **Gates.** A gate passes only on the user's explicit approval. A question, a comment or silence is not approval. A change request loops back inside the same phase. No phase of the chosen tier is skipped.
- **Gates on a file.** A spec, a plan or a combined file is committed with `Status: draft` before its gate. On approval, set `Status: approved` and commit that.
- **Questions.** Ask in batches of at most four. Each question has options, with the recommended one first and its reason.
- **Tests.** Never skip, disable or weaken a test to get green. Never report a result without running the command in the same step and reading its output.
- **Unexpected failure.** For a test that fails for a reason you did not expect, use the debug skill.
- **Git.** No push or force-push without the user's explicit confirmation of that action. Never merge.
- **Branch.** A tier that writes a spec works on its own branch, one branch per spec. Ask first: a new worktree, or the current checkout? Recommend a worktree when the current checkout has uncommitted work. Put a new worktree where the repository keeps its worktrees, otherwise in a folder inside the repository that git ignores; add that folder to `.git/info/exclude` when nothing ignores it yet. Create the branch from the default branch, updated from the remote first, unless the user names another base. Name it by the repository's convention (CONTRIBUTING, recent branch names), otherwise `<type>/<slug>` with a type such as `feat`, `fix`, `refactor`, `chore` or `docs`. Do all later work in that checkout.
- **Several repositories.** When a small or full change needs commits in more than one git repository, or its plan has a `Repositories` table, also read [phases/multi-repo.md](phases/multi-repo.md), before you create a branch. Where it differs from this file or a phase file, it wins.
- **Scope.** Build what was agreed. Report a problem found outside the task; fix it only when the user agrees.
- **Dispatch.** A subagent that replies `NO BRIEF` could not read the plugin's files. Stop, and tell the user that the permission settings block reads of the plugin folder (the README gives the rule that allows them). Dispatch again when reads are allowed.

## 4. Trivial tier

1. Read the file to change and one neighbor.
2. When behavior changes: write the failing test, watch it fail for the missing behavior and not on a missing name or import, then write the minimum code that passes. When a test passes at once, make the code it guards wrong, see it fail, and reverse that edit by hand; report a test that you could not make fail. When no behavior changes (a rename, a comment, a configuration value), add no test.
3. Run the affected tests, and the project's lint and type check.
4. Check the diff against [references/core.md](references/core.md).
5. Report what changed, with the command you ran and its result.

The trivial tier creates no branch, no spec and no plan. Commit only when the user asks.

## 5. Full tier

Six phases, in order. Read a phase's file when you enter the phase, not earlier. The first line of your first reply in each phase is `Phase N — <name>`.

| Phase | File | Ends with |
|---|---|---|
| 1 Discovery | [phases/1-discovery.md](phases/1-discovery.md) | No open business question |
| 2 Design | [phases/2-design.md](phases/2-design.md) | Design report. **Gate.** |
| 3 Spec | [phases/3-spec.md](phases/3-spec.md) | Committed spec. **Gate.** |
| 4 Plan | [phases/4-plan.md](phases/4-plan.md) | Committed plan. **Gate.** |
| 5 Execute | [phases/5-execute.md](phases/5-execute.md) | Choice of mode (**gate**), then every task ticked and, in native mode, every part reviewed |
| 6 Finish | [phases/6-finish.md](phases/6-finish.md) | Pull request, after confirmation |

## 6. References

The principle, stack and SDK files are under `references/`. `core.md` is read by every builder and reviewer in every tier. Read any other file only when a phase file or a plan task names it. Stack and SDK files apply only when the project's dependency manifest lists that stack.
