# Several repositories

Rules for work that needs commits in more than one git repository. They add to the phase files and win where they differ.

## 1. Home

- One repository is the home: it holds the spec, the plan, and the ticks. The others hold only their own code.
- The home is the repository where the session started. When started outside any repository, ask which one is the home and recommend the repository that provides the contract.

## 2. Branches

- When creating the branch, create it under the same name in every repository of the work, from each repository's own default branch (updated from remote first) unless the user names another base.
- Ask about worktrees once for all repositories. Run `git status --short` in every checkout right before asking, and recommend worktrees when any checkout has uncommitted work.
- In every repository other than the home, record the way back as soon as its branch exists:

```
git -C "<checkout>" config "branch.<name>.craft-home" "<absolute path of the home checkout>"
```

- Any repository that joins later gets its branch and this config key then.

## 3. Plan

Add this section to `plan.md` before `## Commands`:

```
## Repositories

In merge order: a repository comes after the ones it depends on. Checkouts are relative to the home checkout.

| Repository | Checkout | Base | Tasks |
|---|---|---|---|
| <name, then "(home)" on the home's row> | <relative path; "." for the home> | <base branch> | <task ids> |
```

- Write `## Commands` and `## Conventions` once per repository, reading each repository's own rule files.
- Each task belongs to one repository (`- Repo: <name>` after `- Goal:`), with paths relative to that repository's root.
- Put tasks that provide a contract before tasks that consume it.
- Each part in `## Parts` holds tasks of one repository only, starting a new part where the repository changes.
- One plan review covers all repositories: `WORKDIR` is the home and `REPOS` names every other checkout. If the reviewer cannot read one, obtain access (section 4) and re-dispatch the same block. Until every checkout was read, the header says `Plan review: open`. If the user declines access, write `Plan review: failed, <reason>` in the header, commit, and report at the gate.

## 4. Execute

- `WORKDIR` and `DIFF` belong to the task's repository; `SPEC` and `PLAN` belong to the home. Commit each task in its own repository and its tick in the home.
- In native mode, each part's `WORKDIR`, `DIFF`, and end-of-part checks belong to its repository, and its `Review` cell commits in the home.
- Before starting or inspecting a task, confirm its checkout exists and is on the work's branch (`git worktree list` if needed; ask if missing).
- On resume, check for task commits and uncommitted work in the task's own checkout.
- The new-session command names every other checkout after the prompt:

```
cd "<home>" && claude "/craft:build execute" --add-dir "<other checkout>" ...
```

- When permissions block another checkout, ask the user to run `/add-dir <checkout>`.

## 5. Finish

Verify every checkout in `## Repositories` is on the branch (section 4), then hand off to `craft:finish-development-branch` as [phase 6](6-finish.md) says, passing the home `PLAN` (which holds `## Repositories`). `craft:finish-development-branch` owns all multi-repo branch reviews, cross-repo contract checks, real-service checks, `run_report`, and linked pull requests in merge order.

On resume with every task ticked, the work remains in phase 6 while any repository with commits has no pull request, or while any draft/`WIP` pull request still lists open real-service checks in its description.
