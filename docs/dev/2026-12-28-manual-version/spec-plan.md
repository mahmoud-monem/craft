# Version 0.7.0, and one number for each pull request

Date: 2026-12-28. Branch: feat/manual-version. Status: approved.

## Context and goal

craft has reached 1.7.0 in ten days, because each pull request with new behavior raises the minor number. The number should say that craft is still before its first stable version, and a jump should be a decision of the owner.

G1 craft restarts at 0.7.0.
G2 Each pull request that changes the plugin raises the last number by one, unless the owner sets the version by hand.
G3 One command does both.

Non-goals: git tags and releases; a raise by CI after the merge, because nobody can push to `main`; the old specs in `docs/dev/`, which stay as records.

## Rules and acceptance criteria

R1 A pull request that changes a file in `skills/`, `claude/`, `rules/`, `.claude-plugin/` or `.antigravity-plugin/` has the version of its base with the last number plus one. Other pull requests need no version, as today.
R2 Any other version, higher or lower, passes only when the newest entry of the changelog is the entry of that version and holds the line `Version set by hand.`
R3 An unchanged version fails, even when its entry holds that line.
R4 A version set by hand is the base of the next raise.
R5 The command without an argument raises the last number by one. With a version as its argument it sets that version and writes the line of R2. Both write the manifest and add an entry with the date of today at the top of the changelog. The author writes the text of the entry.
R9 The step of R5 starts from the version on `origin/main`, where the branch left it. When the newest entry is not there yet, the command gives that entry the new version and keeps its text, so that no entry stays behind for a version that was never released. The same holds after a merge of `main` that brought another entry with the same number: the newest of the two is the one of the branch. Added after the branch review, by decision of the owner.
R6 The command refuses a version that is not `major.minor.patch`, and one that already has an entry in the changelog. It then writes nothing.
R7 A model sets a version by hand only when the owner asks for that number.
R8 The entries 1.0.0 to 1.7.0 become 0.0.0 to 0.7.0, with a note at the top that they were published as 1.x. The entry 0.7.0 holds the line of R2.

AC1 From a base of 0.7.0, the check accepts 0.7.1. From 0.7.9 it accepts 0.7.10.
AC2 From a base of 0.7.0, the check refuses 0.7.2, 0.8.0 and 0.6.0 without the line, and accepts each of them with it.
AC3 From a base of 0.7.0 whose entry holds the line, the check refuses a changed skill with the version 0.7.0.
AC4 A refusal names the version that the check expects, and what to do.
AC5 After the command, with or without an argument, `python -m checker .` finds nothing wrong with the version and the changelog.
AC9 After 0.7.1 and then 0.8.0 on one branch, the changelog has one new entry, 0.8.0, with the text that 0.7.1 had. A second raise stays at 0.7.1.
AC6 The command leaves both files as they were when it refuses, and says why.
AC7 This branch passes `python -m checker.version_raise origin/main`, which has 1.7.0.
AC8 No document says that an update arrives only when the version goes up.

## Design

```
 set_version.py  [NEW, command]          version_raise.py  [CHANGED, command]
   main(argv, root, today) -> int          main(argv) -> int
     |        |        |                   problem_with(changed, before, now,
     |        |        |                                set_by_hand) -> str | None
     |        |        | uses                  | uses            | uses
     |        |        v                       v                 |
     |        |   Changelog  [NEW, checker/changelog.py]         |
     |        |     parse(text) -> Changelog                     |
     |        |     newest -> Entry | None                       |
     |        |     has(version) -> bool                         |
     |        |     with_entry(version, day, set_by_hand) -> str |
     |        |     with_newest_renumbered(the same) -> str      |
     |        |        ^            | has many                    |
     |        |        | uses       v                             |
     |        |        |          Entry  [NEW]                   |
     |        |        |            version, line, set_by_hand   |
     |        |   ReleaseCheck  [CHANGED inside only]            |
     |        |     run(repo) -> list[Violation]                 |
     |        v                                                  v
     |      Version  [CHANGED]  <--------------------------------+
     |        parse(text), next_patch() [NEW]
     v
   manifest.py  [CHANGED]
     parse_manifest(text), with_version(text, version) -> str [NEW]
```

- `Changelog` takes over the reading of entries that is private in `ReleaseCheck`, because three callers need it.
- `Changelog` and `Entry` are immutable. Only `main` reads and writes files.
- The folder and the date are parameters of `main` in `set_version.py`, so its tests need no fixed clock.
- `GitCheckout` [NEW, `checker/git_checkout.py`], used by both commands: `merge_base(base)`, `changed_since(commit)`, `file_at(commit, path)`. It raises `GitError`. Added with R9.
- Error handling: both texts are computed before the first write. `set_version` exits with 0, or with 2 and a message on stderr. `version_raise` keeps its codes 0, 1 and 2.
- Rejected: a script that edits only the manifest, because `ReleaseCheck` then fails until the changelog matches.

## Commands and conventions

- `uv run pytest -q tests/checker` and `uv run pytest -q tests/run_report`, at the same time; `uv run python -m checker .`; `uv run python -m checker.version_raise origin/main`; `uvx ruff check checker tests skills/build/scripts`; `claude plugin validate .`
- Conventional Commits. The checker uses the standard library only. No private name and no home path goes into the repository.
- Tests are functions with a sentence as their name, and use `write_tree` for files.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| `claude plugin update` installs a lower version: 1.7.1 to 0.7.0, then 0.7.0 to 0.7.1 | A scratch marketplace with a plugin from a git URL and a configuration folder of its own, Claude Code 2.1.358 | 2026-12-28 |
| `plugin.json` is the same text after `json.dumps` with an indent of 2 and a last line break | A script that compared both | 2026-12-28 |
| No git tag and no document outside `docs/dev/`, `CHANGELOG.md` and `CONTRIBUTING.md` names a 1.x version of craft | `git tag`, `git grep` | 2026-12-28 |

## Real-service checks

None before the merge. After it, `claude plugin marketplace update craft` and `claude plugin update craft@craft` should install 0.7.0.

## Tasks

### Task 1 — The check accepts one step or a version set by hand  `[x]`
- Goal: `version_raise` follows R1 to R4.
- Spec: G2, R1, R2, R3, R4, AC1, AC2, AC3, AC4
- Size: ~200 lines
- Files: create `checker/changelog.py`, `tests/checker/test_changelog.py`; modify `checker/version.py`, `checker/checks/release.py`, `checker/version_raise.py`, `tests/checker/test_version.py`, `tests/checker/test_version_raise.py`
- Design: `Version.next_patch() -> Version`; `Entry(version, line, set_by_hand)`; `Changelog.parse(text)`, `newest`, `has(version)`; `problem_with(changed, before, now, set_by_hand)`. An entry reaches to the next heading of level 2. The line counts only as a whole line outside a code block. `_problem_since` reads the changelog at `HEAD`; the line counts only when the newest entry has the version of the branch.
- Pattern: none needed
- Test cases:
  - unit: `next_patch` from 0.7.0 and 0.7.9; the newest of two entries; no entry; the line in the newest entry, in an older entry only, inside a sentence, in a code block; `has` for a present and an absent version; one step, two steps, a higher minor, a lower version, each with and without the line; unchanged with the line; a removed and a malformed version with the line; both forms of the message
  - integration: a git repository with a step of one, a jump with the line, a jump without it, a jump whose line is only in an older entry, an unchanged version whose entry holds the line, a branch without a changelog
  - interactions: the tests of `ReleaseCheck` stay as they are and pass
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: none

### Task 2 — A command sets the version  `[x]`
- Goal: one command raises or sets the version in both files.
- Spec: G3, R5, R6, AC5, AC6
- Size: ~180 lines
- Files: create `checker/set_version.py`, `tests/checker/test_set_version.py`, `tests/checker/test_manifest.py`; modify `checker/manifest.py`, `checker/changelog.py`, `tests/checker/test_changelog.py`
- Design: `main(argv, root, today) -> int`; `with_version(text, version) -> str`; `Changelog.with_entry(version, day, set_by_hand) -> str` puts the entry above the newest one, or at the end when there is none.
- Pattern: none needed
- Test cases:
  - unit: `with_version` changes only the version and keeps the order of the keys and text that is not ASCII; `with_entry` above the newest entry, without an entry, with and without the line, and with a heading in a code block above the entries
  - integration: a raise; a version set by hand, higher and lower; both followed by `ReleaseCheck` without a violation; refusals for a malformed version, a version with an entry, the current version, two arguments, a missing manifest, a missing changelog, and a manifest without a valid version when no argument is given, each with both files unchanged
  - interactions: a version set by the command passes `problem_with` through the line it wrote
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: Task 1

### Task 3 — craft is 0.7.0 and the rule is written  `[x]`
- Goal: the repository follows its new rule and says so.
- Spec: G1, R7, R8, AC7, AC8
- Size: ~60 lines
- Files: modify `.claude-plugin/plugin.json`, `CHANGELOG.md`, `CONTRIBUTING.md`, `CLAUDE.md`, `README.md`, `docs/ARCHITECTURE.md`, `.github/pull_request_template.md` when its last line no longer fits
- Design: `CONTRIBUTING.md` holds the rule in "Versions and changelog", without the table of major, minor and patch. It also says what to do when `main` took the same number first: give your entry the next one. `CLAUDE.md` gets the command and one line with R1 and R7. The entry 0.7.0 gets a point that says that the numbers restart.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text and data
  - integration: `python -m checker .` and `python -m checker.version_raise origin/main` pass on the committed branch (AC7); in a scratch clone, a changed skill without a raise fails, and passes after the command and a commit
  - interactions: none
- References: core.md
- Complexity: normal. Depends on: Task 1, Task 2
