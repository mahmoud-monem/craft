# Versioning, changelog and contributor documents

Date: 2026-12-25. Branch: chore/repository-setup. Status: approved. Plan review: none.

## Context and goal

craft has no version number, no changelog, no contribution guide, no pull-request template, no `CLAUDE.md` and no description of its architecture. Each commit on `main` counts as a new version, so nobody can say which one they run or what changed.

Goal: every change that reaches users has a version and a changelog entry, and a contributor, human or model, finds the rules of this repository in one place.

Not in this change: how craft behaves, git tags and GitHub releases. The rules for `main` are a setting on GitHub; they were applied on 2026-12-25 and `CONTRIBUTING.md` describes them.

## Rules and acceptance criteria

R1 `version` stands in `.claude-plugin/plugin.json` only, as `major.minor.patch`.
R2 The newest entry of `CHANGELOG.md` has the version of the manifest.
R3 A pull request that changes a file of the plugin raises the version. Files of the plugin are those under `skills/`, `claude/`, `rules/`, `.claude-plugin/` and `.antigravity-plugin/`.
R4 The numbers mean: major, an approved plan of the version before cannot be continued, or a skill is renamed or removed; minor, new behavior; patch, a fix or a change of wording.
R5 The first number is 1.5.0, the state after #7. The changelog has an entry for each earlier step, and says that those had no number when they were merged.
R6 Each rule stands in one document. The others link to it.

AC1 The structure check fails for a manifest without a version, with a malformed one, for a missing changelog, and for a newest entry with another version.
AC2 On a pull request, CI fails when a file of the plugin changed and the version is the same or lower. It passes when it is higher, when no such file changed, and when the base has no version yet.
AC3 `claude plugin update` brings the numbered version to an installed craft that had none.
AC4 A pull request opened on GitHub starts with the template.
AC5 Each relative link in the new documents leads to a file.

## Design

```
checker/version.py         Version(major, minor, patch)       new   frozen, ordered
                           .parse(text: str) -> Version | None
checker/checks/release.py  ReleaseCheck(manifest, changelog)  new   run(repo) -> list[Violation]
checker/version_raise.py                                      new
    problem_with(changed: Sequence[Path], before: str | None, now: str | None) -> str | None
    main(argv: Sequence[str]) -> int                          usage: python -m checker.version_raise <base>
checker/config.py                                             changed: adds ReleaseCheck
.github/workflows/check.yml                                   changed: a step on pull requests

version_raise ──> Version <── ReleaseCheck
```

- C1 `problem_with` holds the rule and knows no git. `main` reads the changed files (`git diff --name-only <base>...HEAD`) and the manifest of the merge base (`git show`), calls it, and prints the problem.
- C2 `ReleaseCheck` is part of the structure check, because it needs only the files. The raise needs the base branch, so it runs on pull requests only and has its own command.
- C3 An entry of the changelog starts with `## <version> - <date>`. `ReleaseCheck` compares the first one. It does not judge the text of an entry.
- C4 Errors: a manifest that is not JSON is reported by `ManifestPathsCheck` already, so `ReleaseCheck` stays silent about it. When git fails, `main` prints its message and returns 2, as `checker/__main__.py` does for a wrong call.

## Commands and conventions

- Tests: `uv run pytest -q`. Structure: `uv run python -m checker .` Lint: `uvx ruff check checker tests skills/build/scripts`. Manifest: `claude plugin validate .`
- Python 3.11 or later, standard library only, full type annotations, frozen dataclasses for values. Follow the neighbors in `checker/checks/`.
- Tests: one behavior per test, a name that states the outcome, literal expected values. Files on disk come from `tests/checker/tree.py` or `tmp_path`.
- Conventional Commits. No path of a user's home folder and no name of a private product in any file: this repository is public.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| An installed craft without a version updates to `1.5.0` when the manifest gets it. A later commit with the same version answers "already at the latest version". `1.5.1` updates again. | `claude plugin` 2.1.358 with a throwaway configuration folder and a local clone as marketplace | 2026-12-25 |
| `plugin.json` wins over the marketplace entry, and the version should stand in one of them only. | The Claude Code documentation, pages "loading" and "host-marketplace" | 2026-12-25 |
| `claude plugin validate .` warns that a `CLAUDE.md` in the plugin's root is not loaded for users, and still passes. | Run on a clone with such a file | 2026-12-25 |
| The job `check` runs on `push` and on `pull_request`. The rule for `main` requires the check named `check`. | `check.yml` and the rules in force on GitHub | 2026-12-25 |
| `actions/checkout` fetches one commit unless `fetch-depth` says otherwise, so the merge base is missing in CI. | Its documentation | 2026-12-25 |

## Real-service checks

| Id | Do this, and expect this | After task | Needs | Who | Result |
|---|---|---|---|---|---|
| RC1 | Open the pull request of this branch. Expect the new CI step to run and pass, and the check `check` to be the one that the rule for `main` waits for (AC2). | 2 | the pull request | craft | open |
| RC2 | After the merge, run `claude plugin marketplace update craft` and `claude plugin update craft@craft`. Expect version 1.5.0 (AC3). | 3 | the merge | the user | open |

## Decisions taken

Standing answer: on, 2026-12-25

| Id | Task | Question | Choice and reason | Other options |
|---|---|---|---|---|
| D1 | 2 | The workflow runs on `push` and on `pull_request`, so a pull request gets two runs named `check`. Only one of them can hold the version step, and the rule for `main` asks for the name. How is the result made certain? | `push` runs on `main` only. A pull request then has one `check`, the one with the version step, and CI runs half as often. A branch without a pull request is no longer checked. | A job of its own with another name, required by a second entry in the rule for `main` |
| D2 | 2 | The version command and `ReleaseCheck` both read the manifest. Where does that code live? | `checker/manifest.py`, one small function. | A copy in each; a public helper in the module of the check |

## Tasks

### Task 1 — A version that matches the changelog  `[x]`
- Goal: the plugin has a version, the changelog explains it, and the structure check keeps both in step.
- Spec: R1, R2, R4, R5, AC1
- Size: ~230 lines
- Files: create `checker/version.py`, `checker/checks/release.py`, `tests/checker/test_version.py`, `tests/checker/test_release.py`, `CHANGELOG.md`; modify `.claude-plugin/plugin.json`, `checker/config.py`, and tests in `tests/checker/test_integration.py` when their expectations list every violation
- Design: as above, C2 to C4. Messages: `version is missing`, `version is not major.minor.patch: <text>`, `changelog is missing`, `newest entry is <x>, the manifest says <y>`, `changelog has no entry`.
- Pattern: none needed
- Test cases:
  - unit: `1.5.0`; `10.0.12`; `1.5`, `v1.5.0`, `1.5.0-beta`, `01.5.0` and the empty text are refused; 1.10.0 is higher than 1.9.0
  - integration: the five messages of the check; a matching pair passes; a manifest that is not JSON gives no violation of this check; this repository passes
  - interactions: none, the check only reads
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: none

### Task 2 — A pull request raises the version  `[x]`
- Goal: CI refuses a change of the plugin that would not reach its users.
- Spec: R3, AC2
- Size: ~200 lines
- Files: create `checker/version_raise.py`, `checker/manifest.py`, `tests/checker/test_version_raise.py`; modify `checker/checks/release.py`, `.github/workflows/check.yml`
- Design: as above, C1 and C4. CI step `Version raise`, only on `pull_request`, runs `uv run --locked python -m checker.version_raise "origin/$BASE"` with `BASE` from `github.base_ref` through the environment; checkout gets `fetch-depth: 0`.
- Pattern: none needed
- Test cases:
  - unit: a changed skill file with the same, a lower, a higher and a missing version; only README, docs, tests or checker files changed; no version at the base; a file whose name only starts like a plugin folder (`skills-notes.md`)
  - integration: `main` in a temporary git repository with a base branch: refused, accepted, a base that does not exist, and a deleted plugin file, which counts as a change
  - interactions: the base branch moved on after the branch started: only the changes of the branch count
- References: core.md, testing.md, stacks/python.md
- Complexity: normal. Depends on: 1

### Task 3 — The documents  `[x]`
- Goal: a contributor finds setup, rules and architecture, each in one place.
- Spec: R4, R6, AC4, AC5
- Size: ~260 lines
- Files: create `CONTRIBUTING.md`, `CLAUDE.md`, `docs/ARCHITECTURE.md`, `.github/pull_request_template.md`; modify `README.md`, and `CHANGELOG.md`, which gets a link to the meaning of the numbers
- Design:
  - `CONTRIBUTING.md`: setup, the checks, trying a checkout, headless trials, branch and commit names, the version rule with the meaning of the numbers, the changelog format, the rules for `main`, and what never goes into this public repository.
  - The section "Working on the plugin itself" of the README moves there; the README links to it. Its layout section gets the new files.
  - `CLAUDE.md`: at most 40 lines: what the repository is, the commands, the rules that are easy to break, and links.
  - `docs/ARCHITECTURE.md`: the parts and who loads them; the flow of a run with its gates; roles and dispatch; where state lives; the run report; the checker; and the main decisions with their reasons. It links to the specs instead of repeating them.
  - The template: Problem, Approach, How it was checked, Not shown, Look at first, and one checklist line for the version and the changelog.
- Pattern: none needed
- Test cases:
  - unit: none, no code
  - integration: every relative link of the new files leads to a file (AC5), checked by the structure check for the files outside `docs/` and by a one-off command for `docs/ARCHITECTURE.md`; each statement in `docs/ARCHITECTURE.md` about a file is compared with that file
  - interactions: none
- References: core.md, git-github.md
- Complexity: normal. Depends on: 1, 2
