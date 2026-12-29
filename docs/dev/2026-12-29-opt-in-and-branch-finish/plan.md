# Plan: Opt-in craft, tierless build, and single-reviewer branch finish

Spec: docs/dev/2026-12-29-opt-in-and-branch-finish/spec.md. Status: approved. Plan review: 2026-12-29, 21 findings.

## Commands

```bash
uv run pytest -q
uv run python -m checker .
uv run python -m checker.version_raise origin/main
uvx ruff check checker tests skills/build/scripts
uvx complexipy checker tests skills/build/scripts --max-complexity-allowed 15
claude plugin validate .
```

## Conventions

- Follow ASD-STE100 in all documentation, specs, plans, and PR descriptions (active voice, <= 20 words per instruction sentence, <= 25 words per descriptive sentence, noun clusters <= 3 words, vertical lists for 3+ items, <= 6 sentences per paragraph).
- Keep every Python function and method at cognitive complexity 15 or below (`python:S3776`), verified with `uvx complexipy`.
- Follow `PRAG-3` (smallest construct) and `PAT-1` (pattern only for a present problem).
- Keep every relative link inside its own skill folder (`LinkCheck`), and keep every file within its line budget in `checker/config.py`.
- Never commit private product names, home folder paths, keys, or transcript text (`CONTRIBUTING.md`).
- Keep branch-review dispatch fields (`ROLE: reviewer`, `SCOPE: branch`, `WORKDIR:`, `DIFF:`, optional `PLAN:`, with `FINDINGS:` always last) compatible with `skills/build/scripts/run_report/dispatch.py`.
- Try changed model-followed rules before and after in a scratch repository (`CONTRIBUTING.md`) and record both results in the commit message.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| `claude plugin validate` passes (`EXIT=0`) when `.claude-plugin/plugin.json` omits `outputStyles`, `claude/agents/reviewer.md` omits `model` and `effort`, and `skills/finish-development-branch/SKILL.md` is present. | Ran `claude plugin validate` on a temporary plugin directory in `/tmp`. | 2026-12-29 |
| Claude Code's `Agent` tool schema specifies that omitting `model` uses the agent definition's `model`, and when that is also absent, inherits the parent session's model unless `CLAUDE_CODE_SUBAGENT_MODEL` is set. | Read the active `Agent` tool schema description in this session. | 2026-12-29 |
| `tests/checker/` runs only on `tmp_path` fixtures and does not read live repository files; `uv run python -m checker .` validates live repository files. | Grepped `tests/checker/` for repository root references. | 2026-12-29 |
| `skills/build/scripts/run_report/dispatch.py` classifies any dispatch with `SCOPE: branch` and `PLAN:` as `Role.BRANCH_REVIEW` and parses fields only before `FINDINGS:`. | Read `skills/build/scripts/run_report/dispatch.py:9-73`. | 2026-12-29 |
| Antigravity CLI (`~/.gemini/bin/agy`) is not installed on this machine, so `agy plugin list` exact wording cannot be verified locally. | Checked `test -x ~/.gemini/bin/agy`. | 2026-12-29 |

## Real-service checks

| Id | Do this, and expect this | After task | Needs | Who | Result |
|---|---|---|---|---|---|
| RSC1 | In a scratch git repository outside this checkout, run `claude -p --plugin-dir <old/new> --model sonnet` on a 1-line rename request and on a multi-component feature request; confirm the new plugin handles the 1-line edit directly and loads `craft:build` for the large request, and record before/after results in the commit message. | Task 5 | Claude Code CLI auth | craft | passed, 2026-12-29 |
| RSC2 | In a scratch git repository with a planted concurrency or error-path bug on a branch, run `finish-development-branch`'s single branch reviewer (`branch-reviewer.md`) and compare against the old `reviewer.md` (`BUG_HUNT: no`); confirm the single reviewer finds and verifies the planted bug, and record before/after results in the commit message. | Task 1 | Claude Code CLI auth | craft | passed, 2026-12-29 |

## Code-level decisions

C1 Delete `checker/checks/always_on_parity.py` and `tests/checker/test_always_on_parity.py` instead of leaving dead code.
C2 Add an optional `forbidden: Mapping[Path, Collection[str]] | None = None` parameter to `RequiredFrontmatterCheck` so `checker/config.py` forbids `model` and `effort` in `claude/agents/*.md`, iterating the union of `requirements` and `forbidden` paths.
C3 Keep `skills/build/phases/6-finish.md` as a slim Phase 6 entry point that checks native part-review preconditions and hands off to `craft:finish-development-branch` by skill name; move multi-repo finish rules into `skills/finish-development-branch/SKILL.md`.
C4 Delete `rules/AGENTS.md` and `claude/output-styles/craft.md` completely; inline the concise harness action mapping and force-model check in each skill that dispatches subagents or asks questions.
C5 Update `checker/config.py` and `tests/checker/test_integration.py` in the same task that adds or removes each plugin file so `uv run pytest -q` and `uv run python -m checker .` stay green on every commit.

## Class diagram

```mermaid
classDiagram
    class RequiredFrontmatterCheck {
        +name: str
        -_requirements: Mapping~Path, Mapping~str, str | None~~
        -_forbidden: Mapping~Path, Collection~str~~
        +run(repo: Repo) list~Violation~
        -_problems(frontmatter, expected, forbidden) list~str~
    }
    class CheckerConfig {
        +CLAUDE_MANIFEST_PATH_KEYS: tuple~str~
        +AGENT_FRONTMATTER: dict~Path, dict~
        +FORBIDDEN_AGENT_FRONTMATTER: dict~Path, tuple~str, ...~~
        +REQUIRED_FILES: list~Path~
        +BUDGETS: list~Budget~
        +build_checks() list~Check~
    }
    CheckerConfig --> RequiredFrontmatterCheck : builds
```

## Parts

| Part | Tasks | What works after it | Review |
|---|---|---|---|
| 1 | Task 1, Task 2, Task 3, Task 4, Task 5, Task 6 | Full opt-in v2.0.0 plugin with tierless build, standalone single-reviewer finish-development-branch, automatic model/effort selection, updated checker/tests, and updated docs | none |

Mode: native since 2026-12-29T14:10:10Z

## Tasks

### Task 1 — Create standalone `finish-development-branch` skill and register it in `checker/`  `[x]`
- Goal: Add `skills/finish-development-branch/SKILL.md` and `skills/finish-development-branch/briefs/branch-reviewer.md` and register their required files and line budgets in `checker/`.
- Spec: G3, G5, G6, R2, R3, R11, R12, R13, R14, R15, R17, R18, R19, AC2, AC7, AC10.
- Size: ~215 lines.
- Files: create `skills/finish-development-branch/SKILL.md`, `skills/finish-development-branch/briefs/branch-reviewer.md`; modify `checker/config.py`, `tests/checker/test_integration.py`.
- Design:
  - `SKILL.md` (<= 120 lines):
    - Frontmatter: `name: finish-development-branch`, single-line opt-in `description` (<= 50 words).
    - **Context & Draft Resume**: check `git rev-parse --is-inside-work-tree`; detect optional `SPEC`, `PLAN`, `REFS`, `RUN_REPORT` paths passed by Phase 6 (use `REFS` and run `run_report` only when the caller gave their absolute paths; omit both in standalone mode); if resuming a draft/WIP PR that lists open real-service checks, skip branch review and jump straight to real-service checks and marking the draft ready (pushing unpushed code fixes first after confirmation).
    - **Steps**: (1) run full test suite, lint, and type check; (2) check `printenv CLAUDE_CODE_SUBAGENT_MODEL_FORCE CLAUDE_CODE_SUBAGENT_MODEL` and dispatch one branch reviewer (omit `model` to inherit session model, or pass `opus` if session is Haiku/Sonnet; omit `model` when `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`; pass `effort: xhigh`; omit both on Antigravity; on invalid alias report it and ask; retry once on empty/no-verdict output; retry once and union findings when `REFS` was passed and `REFS READ` misses a file); (3) read any recorded minor findings from `git log --format=%B <merge-base>..HEAD -- <plan>` and fix all worthy branch findings plus recorded minors together in one fix round (test first where behavior changes, one commit per fix or group, never drop a disputed finding silently); (4) re-run step 1, and if a blocker or major was fixed dispatch one re-review with `FINDINGS` and a `DIFF` of fix commits only (stop and offer one more round, accept, or stop if a blocker/major remains); (5) run open real-service checks when a plan exists (re-opening passed checks invalidated by later commits; safe key check via `grep -qE` / `test -n "$(printenv NAME)"` without reading values; at most 2 fixes per failed check); (6) report results and run `run_report` if its path was provided; (7) ask before pushing and opening PR, using repo rules/template first and falling back to Conventional Commits title + what/why, spec link if any, test commands run, reviewer focus, and draft/WIP check list; suggest starting a fresh session after finishing.
    - **Multi-repo branches** (when plan has `## Repositories`): verify each checkout is on the branch; dispatch one branch reviewer per repository with `REPOS:` listing other checkouts; one fix round and one re-review per repo; run `run_report` once in home; ask once for all pushes/PRs; open linked PRs in merge order, with drafts only on repos covered by open checks.
    - **Non-git folder**: skip merge-base/commit-range, push, and PR; pass `FILES: <changed paths>` instead of `DIFF:`.
    - **Dispatch block**: `ROLE: reviewer`, `SCOPE: branch`, `WORKDIR:`, `DIFF: <base_hash>..<head_hash>` (or `FILES:` without git), optional `SPEC:`, `PLAN:`, `REFS:`, `REPOS:`, and `FINDINGS:` strictly last (preserving `run_report` parsing).
    - **Harness actions**: Dispatch reviewer (`Agent`, `subagent_type: craft:reviewer` on Claude Code; `invoke_subagent`, type `research` on Antigravity); Ask user (`AskUserQuestion` / `ask_question`, or numbered options).
  - `briefs/branch-reviewer.md` (<= 80 lines): read-only single reviewer brief combining: (1) Read `REFS` if provided, `SPEC`/`PLAN` if provided, `git diff <DIFF>` + `git log <DIFF>` (or `FILES:` when non-git), and repo rule files (project rules win); (2) Adversarial bug hunt (always on): concrete failure scenarios (`input/state -> wrong output/crash`) across null/empty/boundary inputs, error/recovery paths, async/concurrency races, resource cleanup, state lifecycle/staleness, auth/config/env wiring, caller/contract breakage, UI/a11y regressions; (3) Self-verification pass: re-read cited code and callers before reporting to remove false positives, tag unconfirmable items `(unverified)`; (4) Spec traceability & whole-branch coherence (when `SPEC`/`PLAN` given): trace every goal, rule, AC to code and tests, check cross-task duplication, dead code, dependency direction, and `REPOS` cross-repo contracts field by field; (5) Project rules & `REFS`, skipping prose and ASD-STE100 nits on internal `docs/dev/` spec/plan files while still auditing user-facing docs and PR text; (6) Report format (`<path>:<line> — blocker|major|minor — <category>: <problem> — <fix>`, `REFS READ:` when `REFS` given, `VERDICT: approve | changes-required`) and re-review rules (`closed` short line, `open` full line verbatim, new findings on changed lines only).
  - `checker/config.py` & `tests/checker/test_integration.py`: register `skills/finish-development-branch/SKILL.md` (budget 120) and `skills/finish-development-branch/briefs/branch-reviewer.md` (budget 80) in `REQUIRED_FILES`, `BUDGETS`, and `test_integration.py`.
- Pattern: none needed.
- Test cases:
  - unit: `uv run pytest -q` and `uv run python -m checker .` pass with the new budgets, frontmatter, standalone links, and required files.
  - integration: verify `SKILL.md` (<= 120 lines) and `branch-reviewer.md` (<= 80 lines) have zero cross-folder links and zero references to `code-review`.
  - interactions: standalone invocation without spec/plan vs. Phase 6 invocation with spec/plan/refs/run_report vs. draft PR resume vs. non-git folder (`FILES:`) vs. multi-repo branch.
- References: core.md.
- Complexity: complex. Depends on: none.

### Task 2 — Unify `skills/build/SKILL.md`, harden planning/plan-review, and remove `small.md` and `standing-answer.md`  `[x]`
- Goal: Remove tier selection, `phases/small.md`, and `phases/standing-answer.md`, update `checker/config.py` for those removals, inline harness actions and non-git rules in `skills/build/SKILL.md`, and strengthen `4-plan.md` and `briefs/plan-reviewer.md` for first-pass implementation quality.
- Spec: G1, G2, G4, R2, R3, R4, R5, R6, R7, R8, R9, R11, R12, R18, AC2, AC3, AC4, AC5.
- Size: ~245 lines.
- Files: modify `skills/build/SKILL.md`, `skills/build/phases/4-plan.md`, `skills/build/briefs/plan-reviewer.md`, `skills/build/briefs/builder.md`, `skills/build/references/core.md`, `checker/config.py`, `tests/checker/test_integration.py`; delete `skills/build/phases/small.md`, `skills/build/phases/standing-answer.md`.
- Design:
  - `skills/build/SKILL.md` (<= 120 lines): opt-in description (substantial/multi-file/cross-component/ambiguous features and refactors; not small edits or cleanups); Section 1 Resume or start (keeps `spec.md`, `plan.md`, and legacy combined `spec-plan.md` detection; ignores any legacy `Standing answer:` line; treats any draft file missing `Plan review:` as `Plan review: open` while approved plans proceed straight to execution; delegates draft PR resume to Phase 6; starts directly at Phase 1 with no tier prompt); Section 2 Rules (keep conventions, gates, questions, tests, debug handover rule starting with the regression test debug names, git, branch, multi-repo, scope, dispatch `NO BRIEF` + 1-retry on empty/truncated report, and one `Non-git folder` rule skipping branch creation, commits, git log, push, and PR in phases 3–6 and passing `FILES:` instead of `DIFF:`); Section 3 Phases table (1 Discovery through 6 Finish); Section 4 Harness actions (`craft:scout`, `craft:builder`, `craft:reviewer` / Antigravity `research`, `self`; `AskUserQuestion` / `ask_question`); Section 5 References.
  - `skills/build/phases/4-plan.md` (<= 120 lines): step 1 explicitly requires reading **every file the plan will modify (plus direct callers, data writers, and one neighbor of each new file)** before drafting any task; scale task count naturally to spec complexity (1 task or many) by responsibility (one reviewable commit per responsibility); remove the 300-line size cap, the `awk` size check in steps 6 and 9, and the `- Size:` line requirement; expand step 6 self-check for first-pass completeness (every spec item, writers, callers, external contracts, error paths, edge/boundary inputs, concurrency/lifecycle races, auth/config wiring); run `printenv CLAUDE_CODE_SUBAGENT_MODEL_FORCE CLAUDE_CODE_SUBAGENT_MODEL` before plan review and dispatch `plan-reviewer` at `opus` with `effort: high` (omitting `model` if forced, omitting both on Antigravity; on invalid alias report and ask).
  - `skills/build/briefs/plan-reviewer.md` (<= 60 lines): audit first-pass readiness across writers, facts, interactions, callers/contracts, error/boundary paths, concurrency/lifecycle, auth/config wiring, single-responsibility scoping, design, and spec coverage so builders avoid post-implementation fix waves.
  - `skills/build/briefs/builder.md` (<= 60 lines): remove the 450-line size cap (`## Size` section); keep `STATUS: partial` only when a builder discovers a task mixes responsibilities or cannot finish cleanly and commits a working piece.
  - `skills/build/references/core.md`: remove "in every tier" on line 3.
  - `checker/config.py` & `tests/checker/test_integration.py`: remove `phases/small.md` and `phases/standing-answer.md` from `REQUIRED_FILES` and `test_integration.py`.
- Pattern: none needed.
- Test cases:
  - unit: `uv run pytest -q` and `uv run python -m checker .` pass; budgets respected (`SKILL.md` <= 120, `4-plan.md` <= 120, `plan-reviewer.md` <= 60, `builder.md` <= 60).
  - integration: verify zero dead links or mentions of `small.md`, `standing-answer`, 300-line/450-line task caps, or tier selection in `skills/build/SKILL.md`, `4-plan.md`, `plan-reviewer.md`, `builder.md`, `core.md`.
  - interactions: legacy v1.7.0 plan with `Standing answer: on, <date>` (ignored cleanly); legacy draft combined `spec-plan.md` without `Plan review:` line (treated as `open` and reviewed); approved legacy combined `spec-plan.md` (resumes directly at Phase 5); non-git folder start; `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`.
- References: core.md.
- Complexity: complex. Depends on: Task 1.

### Task 3 — Update execution, native, finish, multi-repo phases, and task/part reviewer brief  `[x]`
- Goal: Automate model and effort selection in execution, remove standing answer and leftover tier wording, broaden native-mode recommendation, delegate Phase 6 to `finish-development-branch`, and scope `briefs/reviewer.md` to task and part reviews.
- Spec: G3, G4, G5, G6, R4, R8, R11, R12, R13, R14, R15, R16, R17, R18, AC3, AC5, AC6, AC7, AC8.
- Size: ~230 lines.
- Files: modify `skills/build/phases/5-execute.md`, `skills/build/phases/native.md`, `skills/build/phases/6-finish.md`, `skills/build/phases/multi-repo.md`, `skills/build/briefs/reviewer.md`.
- Design:
  - `skills/build/phases/5-execute.md` (<= 120 lines): Section 1 asks only execution mode (+ new-session option when this session wrote the plan, + missing keys); remove standing-answer, model-confirmation prompt, and tier wording (`5-execute.md:22,28,113`); broaden native-mode recommendation (coupled tasks, shared files, or small/medium plans with few `complex` tasks); run `printenv CLAUDE_CODE_SUBAGENT_MODEL_FORCE CLAUDE_CODE_SUBAGENT_MODEL` and pick `(model, effort)` automatically (builder normal `sonnet`/`medium`, complex `sonnet`/`high`; reviewer normal `sonnet`/`medium`, complex `opus`/`high`; omit `model` when forced; omit both on Antigravity; on invalid alias report and ask); add 1-retry rule on empty/no-`STATUS:`/no-`VERDICT:` output; support `FILES:` instead of `DIFF:` in non-git folders; remove standing-answer branches in §§2, 4, 5.
  - `skills/build/phases/native.md` (<= 120 lines): remove standing-answer redesign branch (stop at `round 3` and ask the user) and remove the "without its size limit" wording; apply automatic `(model, effort)` rule on part reviewer (`opus`/`high` when part holds a `complex` task, else `sonnet`/`medium`); support `FILES:` in non-git folders.
  - `skills/build/phases/6-finish.md` (<= 60 lines): verify every native part is reviewed (otherwise return to Phase 5), then invoke `craft:finish-development-branch` by skill name passing absolute paths for `SPEC`, `PLAN`, `REFS` (`core.md` + all plan refs), and `<this skill's folder>/scripts/run_report` (no standing-answer check, no separate pre-review minor-fix pass, no built-in `code-review`, no cross-folder relative link).
  - `skills/build/phases/multi-repo.md` (<= 100 lines): remove `small` tier rule in §1; replace §5 with a concise handoff note stating Phase 6 passes the home plan (containing `## Repositories`) to `craft:finish-development-branch`, which owns the multi-repo finish steps.
  - `skills/build/briefs/reviewer.md` (<= 60 lines): remove `Check in branch scope` and `BUG_HUNT`; accept `FILES:` when `WORKDIR` has no git; keep task and part checks crisp.
- Pattern: none needed.
- Test cases:
  - unit: `uv run pytest -q` and `uv run python -m checker .` pass; all phase files <= 120 lines and `reviewer.md` <= 60 lines.
  - integration: grep `skills/build/` for `standing-answer`, `small.md`, `code-review`, and stale `tier` references — confirm zero matches.
  - interactions: native mode resume with open part review, switching native <-> subagents, non-git task/part review (`FILES:`), multi-repo Phase 6 handoff.
- References: core.md.
- Complexity: complex. Depends on: Task 1, Task 2.

### Task 4 — Add forbidden-key support to `RequiredFrontmatterCheck` and update `debug` and `scout` skills  `[x]`
- Goal: Extend `RequiredFrontmatterCheck` (TDD) to forbid specified frontmatter keys, and update `skills/debug/SKILL.md` and `skills/scout/SKILL.md` for opt-in triggers, inline harness actions, localized debug fixes, and automatic model+effort selection.
- Spec: G1, G5, G6, R2, R3, R9, R11, R12, AC2, AC6, AC9.
- Size: ~175 lines.
- Files: modify `checker/checks/required_frontmatter.py`, `tests/checker/test_required_frontmatter.py`, `skills/debug/SKILL.md`, `skills/scout/SKILL.md`.
- Writers: none.
- Design:
  - `RequiredFrontmatterCheck.__init__(self, requirements: Mapping[Path, Mapping[str, str | None]], forbidden: Mapping[Path, Collection[str]] | None = None) -> None`: iterate `sorted(set(self._requirements) | set(self._forbidden))` filtered by `repo.exists(path)`; report `f"frontmatter must not set {key}"` for each forbidden key present in `frontmatter`. Keep every function at cognitive complexity <= 15.
  - `tests/checker/test_required_frontmatter.py`: write failing tests first covering a present forbidden key, absent forbidden keys, path present only in `forbidden`, and a file with both a missing required key and a present forbidden key.
  - `skills/debug/SKILL.md` (<= 120 lines): opt-in description (non-trivial bugs, failing/flaky tests, regressions whose root cause is not obvious); inline Harness Actions; update "Hand over the fix" so localized fixes execute directly in steps 7–9, large multi-component fixes hand off to `craft:build`, and bugs sent by an active build task return root cause and regression test to that task.
  - `skills/scout/SKILL.md` (<= 80 lines): opt-in description; update tier table with model and effort (`fast`: `haiku`/`low`, `balanced`: `sonnet`/`medium`, `strongest`: `opus`/`high`); check `printenv CLAUDE_CODE_SUBAGENT_MODEL_FORCE CLAUDE_CODE_SUBAGENT_MODEL` (omit `model` when forced; omit both on Antigravity; on invalid alias report and ask); inline Harness Actions (`Agent`, `subagent_type: craft:scout` / Antigravity `research`).
- Pattern: none needed.
- Test cases:
  - unit: `RequiredFrontmatterCheck` unit tests for forbidden keys, missing files, forbidden-only paths, and combined required + forbidden violations; `uv run pytest -q`, `ruff`, `complexipy`, `checker`.
  - integration: verify `skills/debug/SKILL.md` (<= 120 lines) and `skills/scout/SKILL.md` (<= 80 lines) pass `checker`.
  - interactions: file with both missing required key and present forbidden key reports both; `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` on scout.
- References: core.md, clean-code.md, pragmatic-engineering.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: Task 1, Task 2.

### Task 5 — Remove always-on layer, drop hardcoded agent model/effort, bump to `2.0.0`, and finalize `checker/`  `[x]`
- Goal: Delete `claude/output-styles/craft.md`, `rules/AGENTS.md`, `AlwaysOnParityCheck`, and its tests; remove `model`/`effort` from `claude/agents/*.md`; bump plugin to `2.0.0` with `CHANGELOG.md`; and enforce forbidden `model`/`effort` keys in `checker/config.py`.
- Spec: G1, G5, R1, R10, AC1, AC6, AC9, AC10.
- Size: ~210 lines.
- Files: modify `claude/agents/builder.md`, `claude/agents/reviewer.md`, `claude/agents/scout.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.antigravity-plugin/plugin.json`, `CHANGELOG.md`, `checker/config.py`, `tests/checker/test_integration.py`; delete `claude/output-styles/craft.md`, `rules/AGENTS.md`, `checker/checks/always_on_parity.py`, `tests/checker/test_always_on_parity.py`.
- Writers: none.
- Design:
  - `claude/agents/{builder,reviewer,scout}.md`: remove `model:` and `effort:` frontmatter lines; update `reviewer.md` description to name `craft:build` and `craft:finish-development-branch`.
  - `.claude-plugin/plugin.json`: `"version": "2.0.0"`, remove `"outputStyles"`, update `"description"` (drop "with terse output").
  - `.claude-plugin/marketplace.json` & `.antigravity-plugin/plugin.json`: update `"description"` (drop "with terse output").
  - `CHANGELOG.md`: add `## 2.0.0 - 2026-12-29` entry written for users.
  - `checker/config.py`: remove `AlwaysOnParityCheck`, `RULES_PATH`, `OUTPUT_STYLE_PATH`, `"outputStyles"` from `CLAUDE_MANIFEST_PATH_KEYS`, `HIGH_EFFORT_AGENT_FRONTMATTER`, and `Budget("rules/AGENTS.md", 40)`; set `AGENT_FRONTMATTER = {"name": ANY_VALUE, "description": ANY_VALUE, "tools": ANY_VALUE}` and `FORBIDDEN_AGENT_FRONTMATTER = {Path("claude/agents/builder.md"): ("model", "effort"), Path("claude/agents/reviewer.md"): ("model", "effort"), Path("claude/agents/scout.md"): ("model", "effort")}`; pass `FORBIDDEN_AGENT_FRONTMATTER` to `RequiredFrontmatterCheck`.
  - `tests/checker/test_integration.py`: replace `rules/AGENTS.md` line-budget fixture with `skills/scout/brief.md` (`"line\n" * 61`), remove `always-on-parity` expectation, replace `test_builder_and_reviewer_files_must_run_at_high_effort` with `test_agent_files_must_not_hardcode_model_or_effort`.
- Pattern: none needed.
- Test cases:
  - unit: `tests/checker/test_integration.py` verifies every active checker rule fires and forbidden `model`/`effort` keys on agent files are reported.
  - integration: `uv run pytest -q`, `uv run python -m checker .`, `uv run python -m checker.version_raise origin/main`, `uvx ruff check checker tests skills/build/scripts`, `uvx complexipy checker tests skills/build/scripts --max-complexity-allowed 15`, and `claude plugin validate .` all pass.
  - interactions: `tests/run_report/` passes unchanged.
- References: core.md, clean-code.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: Task 3, Task 4.

### Task 6 — Update repository documentation (`README.md`, `docs/ARCHITECTURE.md`, `CLAUDE.md`, `CONTRIBUTING.md`)  `[ ]`
- Goal: Align all user and contributor documentation with v2.0.0 in ASD-STE100.
- Spec: G1, G2, G3, G4, G5, G6, AC1, AC5, AC9.
- Size: ~210 lines.
- Files: modify `README.md`, `docs/ARCHITECTURE.md`, `CLAUDE.md`, `CONTRIBUTING.md`.
- Design:
  - `README.md`: update overview diagram and text (opt-in loading, no tier table, no 300-line task split rule, no standing answer, no always-on output style, no Phase 5 model prompt); document unified build flow, mandatory first-pass-complete plan review, automatic subagent model and effort selection (including gateway `ANTHROPIC_DEFAULT_*_MODEL` alias resolution and session inheritance), and all 4 skills (`craft:build`, `craft:debug`, `craft:scout`, `craft:finish-development-branch`); update Antigravity section without fabricating an unverified `agy plugin list` string ("lists `craft (enabled)` with its four skills"); update repository layout.
  - `docs/ARCHITECTURE.md`: update Parts diagram and table (no always-on layer, 4 skills), How a run goes (unified tierless flow, no standing answer, Phase 6 hands off to `finish-development-branch` with one reviewer), Where state lives, Checker, and Decisions table.
  - `CLAUDE.md`: update repo summary (remove `rules/`), add `uvx complexipy checker tests skills/build/scripts --max-complexity-allowed 15` under `## Commands`, and remove the outdated "always-on text has two copies" reminder.
  - `CONTRIBUTING.md`: remove `rules/` from the version-raise folder list (`CONTRIBUTING.md:63`) and add `uvx complexipy checker tests skills/build/scripts --max-complexity-allowed 15` under `## Run the checks`.
  - Write all modified documentation in ASD-STE100.
- Pattern: none needed.
- Test cases:
  - unit: `uv run python -m checker .` passes (all relative links in `README.md`, `docs/ARCHITECTURE.md`, `CLAUDE.md`, `CONTRIBUTING.md` resolve).
  - integration: verify no stale references to `rules/AGENTS.md`, `output-styles`, `standing-answer`, `phases/small.md`, or `trivial`/`small`/`full` tiers remain in active documentation.
  - interactions: none (documentation only).
- References: core.md.
- Complexity: normal. Depends on: Task 5.

## Coverage

| Spec item | Task |
|---|---|
| G1, R1, R2, R3, AC1, AC2 | Task 1, Task 2, Task 4, Task 5, Task 6 |
| G2, R4, R5, R6, R7, AC3, AC4 | Task 2, Task 3, Task 5, Task 6 |
| G3, R13, R14, R15, AC7 | Task 1, Task 3, Task 5, Task 6 |
| G4, R8, AC5 | Task 2, Task 3, Task 5, Task 6 |
| G5, R10, R11, R12, AC6 | Task 1, Task 2, Task 3, Task 4, Task 5, Task 6 |
| G6, R9, R16, R17, R18, R19, AC8, AC9, AC10 | Task 1, Task 2, Task 3, Task 4, Task 5, Task 6 |

## Plan review

Nothing left out. All 21 findings from the 2026-12-29 `opus` plan review (10 major, 11 minor) were verified against the code and incorporated into this plan.
