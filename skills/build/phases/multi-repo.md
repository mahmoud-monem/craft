# Several repositories

Rules for work that needs commits in more than one git repository. They add to the phase files, and win where they differ.

## 1. Home

- One repository is the home. It holds the spec, the plan and the ticks. The others hold only their own code.
- The home is the repository where the session started. When the session started outside any repository, ask which one it is, and recommend the one that provides the contract.
- The small tier allows one component per repository and three tasks in total. As soon as one repository depends on an interface that another one changes, stop and propose the full tier.

## 2. Branches

- In the step that creates the branch, create it in every repository of the work, under the same name. Each one starts from its own default branch, updated from its remote first, unless the user names another base for it.
- Ask about worktrees once, for all repositories. Run `git status --short` in every checkout right before you ask, and recommend worktrees when any of them has uncommitted work.
- In every repository other than the home, store the way back as soon as its branch exists:

```
git -C "<checkout>" config "branch.<name>.craft-home" "<absolute path of the home checkout>"
```

- A repository that joins later gets its branch and this setting then.

## 3. Plan

The plan or the combined file gets this section before its commands:

```
## Repositories

In merge order: a repository comes after the ones it depends on. Checkouts are relative to the home checkout.

| Repository | Checkout | Base | Tasks |
|---|---|---|---|
| <name, then "(home)" on the home's row> | <relative path; "." for the home> | <base branch> | <task ids> |
```

- Write the commands and the conventions once per repository. Read that repository's own rule files for them: the harness may have loaded only those of the home.
- A task belongs to one repository. Give it the line `- Repo: <name>` after its goal, and write its paths relative to that repository's root.
- Put the task that provides a contract before the tasks that read it.
- A part of the `## Parts` table holds tasks of one repository only, so a new part starts where the repository changes.
- One plan review covers all repositories: `WORKDIR` is the home, and `REPOS` names every other checkout. When the reviewer could not read one, get access first (section 4) and dispatch the same block again. Until every checkout was read, the header says `Plan review: open`. When the user gives no access, write `Plan review: failed, <reason>` into the header, commit it, and say so at the gate.

## 4. Execute

- `WORKDIR` and `DIFF` belong to the task's repository. `SPEC` and `PLAN` belong to the home. The task is committed in its own repository, and its tick in the home.
- In native mode the same holds for a part: its `WORKDIR`, its `DIFF` and the test suite, lint and type check at its end are those of its repository. Its `Review` cell is committed in the home.
- Before you look at a task or start it, check that its checkout exists and is on the branch of the work. Otherwise `git worktree list` in that repository shows where the branch is. When no checkout holds it, ask the user.
- On resume, look for the task's commits, and for uncommitted changes, in the task's checkout, by the rule of phase 5.
- The command for a new session names every other checkout once, after the prompt:

```
cd "<home>" && claude "/craft:build execute" --add-dir "<other checkout>" ...
```

- When the permission settings block work in another checkout, ask the user to run `/add-dir <checkout>`.

## 5. Finish

- First check every checkout of the table, as section 4 says. Then do the steps of phase 6 for every repository, in its own checkout and with its own commands.
- The recorded minor findings are all in the commits of the plan, in the home. Fix them in one round per repository.
- Dispatch one branch reviewer per repository, all at the same time. `WORKDIR` and `DIFF` belong to that repository, `DIFF` starts at the merge base with its `Base`, and `REFS` holds the references its own tasks name. Add this line after `DIFF`:

```
REPOS: <name and absolute checkout path of every other repository of the plan>
```

- The one fix round and the one re-review of steps 5 and 6 of phase 6 hold per repository, and the question of step 6 names the repository.
- Run the built-in code review once. Name every checkout and its range in that one call.
- A real-service check belongs to the repositories of the tasks it covers: its `After task`, and each other task whose behavior it tries. Run it once, after the fixes in all of them.
- While a check is open, only the pull requests of its repositories are drafts, and each lists the open checks of its own repository. Each one is marked ready when the last of them passes and no repository that those checks cover has an unpushed commit that changes more than the plan.
- Run the report script once, with the plan of the home.
- A re-review goes to the repository that got the fix commits, with its `WORKDIR` and `DIFF`, also when the reviewer of another one reported the finding.
- When a reviewer could not read a checkout, get access first (section 4). Then dispatch it again with the same block and the whole branch as `DIFF`.
- Ask once, for all pushes and all pull requests together. Name every branch and every pull request in the question.
- Open one pull request per repository, in merge order. Each description states the merge order, and links the spec and the other pull requests. When the last one is open, update the earlier descriptions, so that each one links all the others.
- On resume with every task ticked, the work is in phase 6 as long as a repository with commits has no pull request. It is also there while the draft pull request of a repository that a check covers holds in its description the list of checks that the skill file names for a draft. A title that starts with `WIP` counts as a draft. Go on as the skill file says for a draft.
