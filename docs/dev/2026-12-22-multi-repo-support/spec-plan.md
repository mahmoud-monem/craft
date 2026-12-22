# Multi-repo support for the build skill

Date: 2026-12-22. Branch: feat/multi-repo-support. Status: approved.

## Context and goal

The build skill assumes one repository: one branch, one set of commands, one pull request. Three real runs of craft (19 to 22 December 2026) changed two or three repositories each, and the session improvised every time:

- One repository held the spec and the plan. The same branch name was used in every repository, each from its own default branch.
- Dispatches pointed `WORKDIR` and `DIFF` at the task's repository. One run added an unofficial `RULES:` line, so that a branch reviewer did not report the items of another repository as missing, and compared the backend's answers with what the clients read.
- Each repository got its own pull request, with a stated merge order.

What does not hold there today:

- A session that starts in another repository of the work does not find the plan.
- A task that is built and not ticked looks unbuilt, because the resume rule looks for its commits in the plan's repository only.
- No rule says which project rules, commands and checks belong to which task, and no review looks at the contract between the repositories.

Goal: a change that needs commits in several git repositories runs by written rules, and a run in one repository pays almost nothing for them.

Not in this change: tasks that run in parallel, the test-first loop of the builder brief, and the debug and scout skills.

## Rules and acceptance criteria

R1 One home repository holds the spec, the plan and the ticks: the one where the session started. When the session started outside any repository, the session asks, and recommends the repository that provides the contract.
R2 Every repository of the work gets a branch with the same name, from its own updated default branch. One question covers the worktrees of all of them. It recommends worktrees when any of the checkouts has uncommitted work.
R3 Every other repository stores the absolute path of the home checkout in its git config, under `branch.<name>.craft-home`. A session that starts there continues from the home checkout. When the path no longer exists, the session asks the user.
R4 The small tier may span several repositories when there are at most three tasks in total and no repository depends on an interface that another one changes in this work. When such a dependency appears later, the session stops and proposes the full tier.
R5 A plan or a combined file for several repositories lists them in a `Repositories` table, in merge order, provider first, with the checkout relative to the home checkout, the base branch and the tasks. Every task names its repository. Commands and conventions are written per repository, from that repository's own rule files.
R6 A task's `WORKDIR` and `DIFF` belong to its repository. `SPEC`, `PLAN` and the ticks belong to the home repository. On resume, a task counts as built when a commit on the branch in its repository does what the task asks, commits of ticked tasks set aside. The same rule holds in one repository (changed on 2026-12-22 after the branch review, with the owner's approval: the first rule compared commit times, which a rebase and a change of the plan in the middle of a task both defeat).
R7 Only the rule files of the task's own repository apply to its builder and its reviewer, also when the harness has loaded those of another repository.
R8 In phase 6 every repository runs its own checks and gets its own branch reviewer. Its dispatch names the other checkouts in a `REPOS` line. The reviewer compares each contract that the diff provides or reads with the code on the other side, and does not report an item as missing when it belongs to a task of another repository. The recorded minor findings are fixed in one round per repository. The built-in code review runs once, over all branches.
R9 There is one pull request per repository, opened in merge order after one confirmation that names them all. Each states the merge order and links the others.

AC1 `/craft:build continue`, started in the other repository's checkout, names the next unticked task of the plan in the home repository.
AC2 When the stored home path does not exist, that session asks where the work lives and changes nothing.
AC3 When the next task's commit already exists in the other repository and the task is not ticked, a resumed session goes on with its check and its review, and does not build it again.
AC4 Asked for a new endpoint and the client that reads it, in two repositories, the session proposes the full tier. Asked for one independent change in each, it proposes the small tier.
AC5 In a small-tier trial over two repositories, both get the same branch from their default branch, the other one holds the pointer, and the combined file holds the `Repositories` table with relative checkouts, a `Repo` line per task, and commands per repository.
AC6 In that trial, the task of the other repository is committed there and ticked in the home repository.
AC7 A branch reviewer given a client that reads a field the API does not send reports the mismatch as a blocker or a major finding, and reports no item of the other repository as missing.
AC8 In that trial, phase 6 dispatches one branch reviewer per repository, each with a `REPOS` line, and asks once before it pushes both branches and opens both pull requests.
AC9 A session resumed in a single-repository plan does not open `phases/multi-repo.md`.
AC10 `uv run pytest -q` and `uv run python -m checker .` pass, and `claude plugin validate .` reports no error.

## Design

No class or interface changes. The change is skill text and one data table of the checker.

```
skills/build/SKILL.md (changed: R1, R3, R4)
  └─ phases/multi-repo.md (NEW: R1 to R6, R8, R9)
       ├─ wins over ─> phases/3-spec, 4-plan, 6-finish, small (unchanged)
       │               phases/5-execute (changed: R6)
       └─ REPOS line ─> briefs/reviewer.md (changed: R7, R8)
                        briefs/builder.md  (changed: R7)
checker/config.py (changed) ── requires ─> phases/multi-repo.md
README.md (changed)
```

- **One file, read only when needed.** `SKILL.md` says when to read it: the change needs commits in more than one git repository, or the plan has a `Repositories` table. Where it differs from a phase file, it wins. Rejected: the rules spread over the phase files, because every run in one repository would pay for them.
- **The contract is checked by the branch reviewers that run anyway.** Rejected: an extra contract reviewer, which costs one more dispatch at `xhigh` in every such run.
- **The pointer is git config.** It is visible from every worktree of the repository and is removed with the branch (both checked on 2026-12-22 with git). Nothing is committed for it. It works only on the machine that created the branch.
- **Checkouts are written relative to the home checkout**, so the committed plan holds no user name. Dispatches still carry absolute paths.
- **Built tasks are found by content**: the message and the files of each commit against the goal and the files of the task. Rejected: commit times (see R6), and commit hashes in the tick commits, which a rebase changes.
- **The new-session command puts the prompt before `--add-dir`**, because that option takes several values: `cd "<home>" && claude "/craft:build execute" --add-dir "<other checkout>"`.
- **Errors.** A stale pointer or a missing checkout leads to a question, never to a guess.

## Commands and conventions

- Tests: `uv run pytest -q`. Structure: `uv run python -m checker .`. Manifest: `claude plugin validate .`.
- Trials: headless `claude -p` sessions with this checkout loaded by `--plugin-dir` and the installed `craft@craft` disabled for the session through `--settings`. They run in two scratch repositories with local bare remotes, an API and a client. Independent trials run at the same time, at most three at once.
- Conventional Commits; commit message bodies say why. Prose follows the house style: short imperative sentences, one idea each.
- Line budgets: `SKILL.md` and phase files 120 lines, briefs 60.

## Tasks

### Task 1 — Tier, branches, plan and resume across repositories  `[x]`
- Goal: work over several repositories starts, is planned, is built and is resumed by written rules.
- Spec: R1 to R6, AC1 to AC6, AC9, AC10.
- Files: create `skills/build/phases/multi-repo.md`; modify `skills/build/SKILL.md`, `skills/build/phases/5-execute.md` (the rule for built tasks, after the branch review), `checker/config.py`, `tests/checker/test_integration.py`.
- Design:
  - `checker/config.py`: `REQUIRED_FILES` gains `skills/build/phases/multi-repo.md`. The existing budget of `skills/build/phases/*.md` covers it.
  - `SKILL.md`, section 1: before the search for a plan, `git config --get branch.<current branch>.craft-home`. When it prints a path, the search and the work go on in that checkout.
  - `SKILL.md`, section 2: the small row and the upgrade rule carry R4.
  - `SKILL.md`, section 3: one rule, "Several repositories", with the two conditions for reading the new file and the sentence that it wins.
  - `multi-repo.md`: sections for home and branches (R1 to R3, with the `git config` command), the plan (R5, with the table template and the `Repo` line), and execution (R6, with the check of the task's checkout, where to look for a built task and for uncommitted changes, and the new-session command).
- Pattern: none needed.
- Test cases:
  - unit: with the real configuration, a plugin without `skills/build/phases/multi-repo.md` is reported as "required file is missing". The checker passes on the repository (budgets, links).
  - integration: before the change, a session in the client's checkout is asked to continue (red for AC1). After the change: AC1, AC2, AC3, AC4 (two requests), AC5, AC6 and AC9. The transcripts show which files each session opened.
- References: core.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: none.

### Task 2 — Review and pull requests across repositories  `[x]`
- Goal: every branch is reviewed for its own part and for the contracts it shares, and the work ends as linked pull requests.
- Spec: R7, R8, R9, AC7, AC8, AC10.
- Files: modify `skills/build/phases/multi-repo.md`, `skills/build/briefs/reviewer.md`, `skills/build/briefs/builder.md`, `README.md`.
- Design:
  - `multi-repo.md`: a section for phase 6 with the `REPOS` line (each other repository's name and the absolute path of its checkout), which goes into the branch-scope block only; one fix round per repository for recorded minor findings; one built-in review that names every checkout and its range; and R9.
  - `reviewer.md`: the project's rule files are those of `WORKDIR`. In branch scope, with `REPOS`: judge the part of `WORKDIR`, report an item as missing only when no task of another repository holds it, and compare each contract with the other side.
  - `builder.md`: with several repositories, the builder reads the commands and the conventions of the task's `Repo`, and the rule files of another repository do not apply.
  - `README.md`: the small row of the tier table, a short section on several repositories (the home repository, the pointer, one pull request per repository), and `/add-dir` for the other checkouts.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes (budgets, links).
  - integration: a branch reviewer on the client of the scratch pair, whose code reads `customerName` where the API sends `customer_name`, before the change (recorded, red or not) and after it (AC7). The trial of Task 1 goes on through phase 6 up to the confirmation question (AC8).
- References: core.md.
- Complexity: normal. Depends on: 1.

## Trial results

Headless sessions on 2026-12-22 with Claude Code 2.1.354 and Sonnet 5.6 as the main session, in scratch pairs of an API and a client repository.

Task 1, before the change:

- The home beside the client in one folder: the session found the plan by searching the neighbor folder. No red case.
- The home in another folder: the session said "Nothing to resume" and asked what to build. This is the red case of AC1.
- The client's task built and not ticked, started from the home: the session already found the commit and reviewed it. There was no red case for AC3. The rule makes certain what the model had inferred.

Task 1, after the change:

- AC1: from the client, with the home in another folder, the session named Task 2 as the next task and asked for the mode.
- AC2: with a stored path that does not exist, it asked where the work lives and changed nothing. After the fix round, it also asked when the home checkout was on another branch.
- AC3: from the client, it found the built commit with the command of the design, checked it, had it reviewed and ticked it in the home. It built nothing again.
- After the fix round, an unbuilt task of the home was named as not built. The first text would have taken it for built: the command lists the last plan commit itself when it runs in the home.
- AC4: an endpoint with its page got "Tier: full", because the page depends on the new interface. Two independent changes got "Tier: small".
- AC5: a small-tier run through every gate. Both worktrees got the same branch from `origin/main`, the client held the pointer, and the combined file held the table with a correct relative checkout, a `Repo` line per task, and commands per repository.
- AC6: in the same run, the client's task was committed in the client and ticked in the home.
- AC9: a session on a plan for one repository did not open `phases/multi-repo.md`.
- Two weak spots showed up and were fixed: the session called a checkout clean from an old `git status`, and it named one checkout twice in the new-session command. Both were tried again after the fix.

Task 2, before the change:

- AC7: reviewers given the old dispatch block and brief found a mismatched field from the client's side (two runs) and from the API's side (two runs), and reported nothing as missing. There was no red case: in a pair this small, the reviewer follows the path of the spec to the other checkout. They wrote paths in the other repository in three different forms.

Task 2, after the change:

- AC7: the same two mismatches were reported as blockers, with paths in the one form `<repository>/<path>`. A correct pair was approved from both sides, with no item of the other repository reported as missing.
- With the client's checkout unreadable, the first text approved with a minor note. After the fix round, the review returned a blocker and `changes-required`.
- AC8: phase 6 of the small-tier run, started in a new session. It fixed the recorded minor finding first, dispatched one branch reviewer per repository at the same time, each with a `REPOS` line, and ran the built-in code review once over both. It asked once before pushing both branches, and pushed nothing.
- Not tried: opening linked pull requests (R9 and that part of AC8). The scratch remotes are not on GitHub, and the session said so in its question.

After the branch review:

- The first rule for built tasks failed in two ways that plain git reproduces: after a rebase of the client, the commit of a ticked task was listed as new, and after a decision was written into the plan, a built task was listed as nothing. The older rule of phase 5 failed the second way in one repository too.
- With the new rule, a session named the unbuilt task as unbuilt after a rebase, and recognized the built task after a decision commit, over two repositories and in one.
- With a built task in the client and the client's checkout on `main`, the first text found the task and said that it would switch the checkout. Now the session asks first.
- A new request in the client, on a branch whose home is the API, was done in the client before and after the change of the wording. No red case.
- With every task ticked and the client's checkout on `main`, a session that entered phase 6 asked where to check out the branch, with the text before and after the rule that covers this. The prompt asked for the branch of each checkout, so this is weak evidence that the rule was needed.
