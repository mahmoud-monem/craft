# Plan: Opt-in craft, tierless build, and single-reviewer branch finish

Spec: docs/dev/2026-12-29-opt-in-and-branch-finish/spec.md. Status: draft. Plan review: open.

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
- Keep branch-review dispatch fields (`ROLE: reviewer`, `SCOPE: branch`, `WORKDIR:`, `DIFF:`, optional `PLAN:`) compatible with `skills/build/scripts/run_report/dispatch.py`.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| `claude plugin validate` passes (`EXIT=0`) when `.claude-plugin/plugin.json` omits `outputStyles`, `claude/agents/reviewer.md` omits `model` and `effort`, and `skills/finish-development-branch/SKILL.md` is present. | Ran `claude plugin validate` on a temporary throwaway plugin directory in `/tmp`. | 2026-12-29 |
| `tests/checker/` runs only on `tmp_path` fixtures and does not read live repository files directly; `uv run python -m checker .` validates live repository files. | Grepped `tests/checker/` for file-path references to the repository root. | 2026-12-29 |
| `skills/build/scripts/run_report/dispatch.py` classifies any dispatch with `SCOPE: branch` and `PLAN:` as `Role.BRANCH_REVIEW` regardless of which skill dispatched it. | Read `skills/build/scripts/run_report/dispatch.py:50-73`. | 2026-12-29 |

## Real-service checks

| Id | Do this, and expect this | After task | Needs | Who | Result |
|---|---|---|---|---|---|
| RSC1 | In a scratch directory outside this repository, run `claude -p --plugin-dir <checkout> --model sonnet` with a trivial 1-line edit request and a large multi-component feature request; confirm the agent handles the small edit directly and invokes `craft:build` for the large request. | Task 4 | Claude Code CLI auth | craft | open |

## Code-level decisions

C1 Delete `checker/checks/always_on_parity.py` and `tests/checker/test_always_on_parity.py` instead of leaving dead code.
C2 Add an optional `forbidden: Mapping[Path, Collection[str]] | None = None` parameter to `RequiredFrontmatterCheck` so `checker/config.py` explicitly forbids `model` and `effort` in `claude/agents/*.md`, preventing future silent model-downgrade regressions.
C3 Keep `skills/build/phases/6-finish.md` as a slim Phase 6 entry point that checks native part-review preconditions and hands off to `craft:finish-development-branch` by skill name, so `skills/build/SKILL.md` resume rules and `LinkCheck` standalone-skill rules both remain clean.
C4 Delete `rules/AGENTS.md` and `claude/output-styles/craft.md` completely; inline the 2-line harness action mapping directly in each skill that dispatches subagents or asks questions.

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
        +AGENT_FRONTMATTER: dict
        +FORBIDDEN_AGENT_KEYS: tuple~str~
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

## Tasks

### Task 1 — Create standalone `finish-development-branch` skill with single comprehensive branch reviewer  `[ ]`
- Goal: Add `skills/finish-development-branch/SKILL.md` and `skills/finish-development-branch/briefs/branch-reviewer.md` implementing single-reviewer whole-branch review and PR finishing.
- Spec: G3, G5, G6, R2, R3, R11, R12, R13, R14, R15, R17, R18, R19, AC2, AC7, AC10.
- Size: ~190 lines.
- Files: create `skills/finish-development-branch/SKILL.md`, `skills/finish-development-branch/briefs/branch-reviewer.md`.
- Design:
  - `SKILL.md` (<= 120 lines): frontmatter (`name: finish-development-branch`, single-line opt-in `description` <= 50 words); sections for Scope & Context Detection (git vs. non-git, optional craft spec/plan, optional multi-repo `## Repositories`), Steps (1 full test/lint/type-check, 2 single branch reviewer dispatch — inherit session model or `opus` when session is Haiku/Sonnet, `effort: xhigh`, honoring `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` and Antigravity, 3 single fix round folding in any recorded plan minor findings from `git log --format=%B`, 4 re-run checks + at most one re-review on fix commits when a blocker/major was fixed, stopping to ask if blocker/major remains, 5 real-service checks when a plan exists, 6 report + `run_report` when a plan exists, 7 confirm push and PR + draft/multi-repo PR rules + suggest starting a fresh session), Dispatch Block (`ROLE: reviewer`, `SCOPE: branch`, `WORKDIR:`, `DIFF:`, optional `SPEC:`, `PLAN:`, `REFS:`, `REPOS:`, `FINDINGS:`), Empty-Report Retry, and Harness Actions.
  - `briefs/branch-reviewer.md` (<= 80 lines): read-only single reviewer brief combining adversarial bug hunting (concrete failure scenarios: inputs/state -> failure across boundaries, error/recovery, async/concurrency, resource cleanup, state lifecycle/staleness, config/auth wiring, caller/contract breakage, UI/a11y), mandatory self-verification pass before reporting, spec traceability & whole-branch coherence (when `SPEC`/`PLAN` provided), multi-repo contract verification (when `REPOS` provided), project rules (win over references) + `REFS`, skip ASD-STE100 prose nits on internal `docs/dev/` files while still checking user-facing docs/PR text, and strict report format (`<path>:<line> — blocker|major|minor — <category>: <problem> — <fix>`, optional `REFS READ:`, `VERDICT: approve | changes-required`).
- Pattern: none needed.
- Test cases:
  - unit: verify frontmatter, line budgets (<= 120 and <= 80), relative links stay inside `skills/finish-development-branch/`, and no home paths.
  - integration: verify `DispatchBlock.parse()` classifies the dispatch block as `Role.BRANCH_REVIEW` when `PLAN:` is present.
  - interactions: standalone invocation without spec/plan vs. Phase 6 invocation with spec/plan/refs vs. non-git directory vs. multi-repo checkout.
- References: core.md.
- Complexity: complex. Depends on: none.

### Task 2 — Unify `skills/build/SKILL.md` into tierless workflow and strengthen planning and plan review  `[ ]`
- Goal: Remove tier selection, `phases/small.md`, and `phases/standing-answer.md`, inline harness actions in `build`, and harden `4-plan.md` and `briefs/plan-reviewer.md` for first-pass implementation quality.
- Spec: G1, G2, G4, R2, R3, R4, R5, R6, R7, R8, R11, R12, R18, AC2, AC3, AC4, AC5.
- Size: ~220 lines.
- Files: modify `skills/build/SKILL.md`, `skills/build/phases/4-plan.md`, `skills/build/briefs/plan-reviewer.md`; delete `skills/build/phases/small.md`, `skills/build/phases/standing-answer.md`.
- Design:
  - `skills/build/SKILL.md` (<= 120 lines): opt-in description (substantial/multi-file/cross-component/ambiguous tasks; not small edits or cleanups); Section 1 Resume or start (keeps detection of `spec.md`, `plan.md`, and legacy combined `spec-plan.md`; removes `small` and tier-picking fallback, starting directly at Phase 1; handles non-git folders by skipping branch/git-diff checks); Section 2 Rules in every phase (keep project conventions, gates, questions, tests, debug on unexpected failure, git, branch, multi-repo, scope, dispatch `NO BRIEF` + empty-report retry); Section 3 Phases table (1 Discovery through 6 Finish); Section 4 Harness actions (Claude Code and Antigravity); Section 5 References.
  - `skills/build/phases/4-plan.md` (<= 120 lines): scale tasks naturally to spec complexity (1 task or many); explicitly include test code in `Size` estimates; expand step 6 self-check to cover every spec item, writers, callers, external contracts, error paths, edge/boundary cases, concurrency/lifecycle races, and auth/config wiring; dispatch `plan-reviewer` automatically at `opus` with `effort: high` (honoring `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` and Antigravity).
  - `skills/build/briefs/plan-reviewer.md` (<= 60 lines): explicitly audit first-pass completeness — writers, facts, interactions, callers/contracts, error/boundary paths, concurrency/lifecycle, auth/config wiring, test-inclusive sizing, design, and spec coverage — so builders do not need post-implementation fix waves.
- Pattern: none needed.
- Test cases:
  - unit: verify line budgets (<= 120 for `SKILL.md` and `4-plan.md`, <= 60 for `plan-reviewer.md`), no dead links to `small.md` or `standing-answer.md`, valid skill frontmatter.
  - integration: verify `skills/build/SKILL.md` resume rules still cover draft files, `Plan review: open`, native parts, unticked tasks, phase 6, and draft PR checks.
  - interactions: legacy combined `spec-plan.md` resume, non-git directory start, `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` during plan review.
- References: core.md.
- Complexity: complex. Depends on: none.

### Task 3 — Update execution and finish phases for automatic model/effort, no standing answer, and single-reviewer handoff  `[ ]`
- Goal: Remove standing answer and manual model prompts from execution, automate model and effort selection, broaden native-mode recommendation, delegate Phase 6 to `finish-development-branch`, and scope `briefs/reviewer.md` to task and part reviews.
- Spec: G3, G4, G5, G6, R8, R11, R12, R13, R14, R15, R16, R17, AC5, AC6, AC7, AC8.
- Size: ~230 lines.
- Files: modify `skills/build/phases/5-execute.md`, `skills/build/phases/native.md`, `skills/build/phases/6-finish.md`, `skills/build/phases/multi-repo.md`, `skills/build/briefs/reviewer.md`.
- Design:
  - `skills/build/phases/5-execute.md` (<= 120 lines): Section 1 asks only execution mode (+ new-session option when planning happened in this session, + missing keys); remove standing-answer and model-confirmation prompts; broaden native-mode recommendation (coupled tasks, shared files, or small/medium plans with few `complex` tasks; note native avoids the 450-line split cap); add automatic model and effort selection table (builder normal `sonnet`/`medium`, complex `sonnet`/`high`; reviewer normal `sonnet`/`medium`, complex `opus`/`high`; `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` omits `model`; Antigravity omits both); add 1-line empty/truncated subagent retry rule; remove standing-answer branches from sections 2, 4, and 5.
  - `skills/build/phases/native.md` (<= 120 lines): remove standing-answer redesign branch (stop at `round 3` and ask the user); dispatch part reviewer using automatic `(model, effort)` rule (`opus`/`high` if part contains a `complex` task, else `sonnet`/`medium`).
  - `skills/build/phases/6-finish.md` (<= 120 lines): remove standing-answer check, built-in `code-review`, and separate pre-review minor-fix pass; verify every native part is reviewed, then invoke `craft:finish-development-branch` by skill name with absolute paths to `SPEC`, `PLAN`, `REFS`, `scripts/run_report`, and (when multi-repo) `## Repositories`.
  - `skills/build/phases/multi-repo.md` (<= 120 lines): remove `small` tier mention and built-in `code-review` line; keep cross-repo home, branches, plan, execute, and finish rules aligned with `finish-development-branch`.
  - `skills/build/briefs/reviewer.md` (<= 60 lines): remove `Check in branch scope` and `BUG_HUNT` (now owned by `finish-development-branch/briefs/branch-reviewer.md`); keep task and part scope checks crisp.
- Pattern: none needed.
- Test cases:
  - unit: verify line budgets (<= 120 for phases, <= 60 for `reviewer.md`), zero references to `standing-answer`, `small.md`, or `code-review`, and valid internal links.
  - integration: verify `6-finish.md` contains no cross-skill relative link to `skills/finish-development-branch/`.
  - interactions: native mode resume with open part review, switching native <-> subagents, multi-repo Phase 6 handoff.
- References: core.md.
- Complexity: complex. Depends on: Task 1, Task 2.

### Task 4 — Update `debug`, `scout`, agent definitions, manifests, and remove always-on files  `[ ]`
- Goal: Make `debug` and `scout` opt-in with inline harness actions and automatic effort/model selection, remove hardcoded `model`/`effort` from `claude/agents/*.md`, bump manifest to `2.0.0`, and delete always-on files.
- Spec: G1, G5, R1, R2, R3, R9, R10, R11, R12, AC1, AC2, AC6.
- Size: ~130 lines.
- Files: modify `skills/debug/SKILL.md`, `skills/scout/SKILL.md`, `claude/agents/builder.md`, `claude/agents/reviewer.md`, `claude/agents/scout.md`, `.claude-plugin/plugin.json`, `.antigravity-plugin/plugin.json`; delete `claude/output-styles/craft.md`, `rules/AGENTS.md`.
- Design:
  - `skills/debug/SKILL.md` (<= 120 lines): opt-in description (non-trivial bugs, failing/flaky tests, regressions whose root cause is not obvious); inline Harness Actions; update "Hand over the fix" so localized fixes run directly in steps 7–9, large multi-component fixes hand off to `craft:build`, and bugs sent from an active build task return the root cause to that task.
  - `skills/scout/SKILL.md` (<= 80 lines): opt-in description; update model table to pair tier with effort (`fast`: `haiku`/`low`, `balanced`: `sonnet`/`medium`, `strongest`: `opus`/`high`; honor `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` and Antigravity); inline Harness Actions.
  - `claude/agents/{builder,reviewer,scout}.md`: remove `model:` and `effort:` frontmatter lines; update `reviewer.md` description to name `craft:build` and `craft:finish-development-branch`.
  - `.claude-plugin/plugin.json`: set `"version": "2.0.0"`, remove `"outputStyles"`, update `"description"` (remove "with terse output").
  - `.antigravity-plugin/plugin.json`: update `"description"` (remove "with terse output").
  - Delete `claude/output-styles/craft.md` and `rules/AGENTS.md`.
- Pattern: none needed.
- Test cases:
  - unit: verify `claude plugin validate .` exits 0 with no new warnings or errors.
  - integration: verify `skills/debug/SKILL.md` (<= 120 lines) and `skills/scout/SKILL.md` (<= 80 lines) have valid frontmatter and links.
  - interactions: `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` on scout, localized vs. large fix in debug.
- References: core.md.
- Complexity: normal. Depends on: Task 1, Task 2.

### Task 5 — Update `checker/`, `tests/checker/`, and `CHANGELOG.md`  `[ ]`
- Goal: Remove `AlwaysOnParityCheck`, add forbidden-frontmatter checking for agent files, register `finish-development-branch` in `checker/config.py`, update tests test-first, and add the `2.0.0` changelog entry.
- Spec: G1, G3, G4, G5, R1, R4, R8, R10, R13, AC1, AC5, AC6, AC9, AC10.
- Size: ~210 lines.
- Files: modify `checker/checks/required_frontmatter.py`, `checker/config.py`, `tests/checker/test_required_frontmatter.py`, `tests/checker/test_integration.py`, `CHANGELOG.md`; delete `checker/checks/always_on_parity.py`, `tests/checker/test_always_on_parity.py`.
- Writers: none (static checker only reads files).
- Design:
  - `RequiredFrontmatterCheck.__init__(self, requirements: Mapping[Path, Mapping[str, str | None]], forbidden: Mapping[Path, Collection[str]] | None = None) -> None`: checks both required keys/values and that no forbidden key appears in frontmatter (`f"frontmatter must not set {key}"`). Keep cognitive complexity <= 15.
  - `checker/config.py`: remove `AlwaysOnParityCheck`, `RULES_PATH`, `OUTPUT_STYLE_PATH`, `"outputStyles"` from `CLAUDE_MANIFEST_PATH_KEYS`, `HIGH_EFFORT_AGENT_FRONTMATTER`, `small.md`, `standing-answer.md`, and `Budget("rules/AGENTS.md", 40)`; set `AGENT_FRONTMATTER = {"name": ANY_VALUE, "description": ANY_VALUE, "tools": ANY_VALUE}` and `FORBIDDEN_AGENT_FRONTMATTER` forbidding `("model", "effort")` on `builder.md`, `reviewer.md`, and `scout.md`; add `Path("skills/finish-development-branch/SKILL.md")` and `Path("skills/finish-development-branch/briefs/branch-reviewer.md")` to `REQUIRED_FILES` and `BUDGETS` (`120` and `80`).
  - `tests/checker/test_required_frontmatter.py`: add tests proving forbidden keys are reported and absent forbidden keys pass.
  - `tests/checker/test_integration.py`: update fixture for removed `rules/AGENTS.md` and `always-on-parity`, replace high-effort test with forbidden `model`/`effort` agent test, update parametrized required-file test to check `finish-development-branch` files alongside `multi-repo.md` and `plan-reviewer.md`.
  - `CHANGELOG.md`: add `## 2.0.0 - 2026-12-29` entry in plain user-facing language.
- Pattern: none needed.
- Test cases:
  - unit: `RequiredFrontmatterCheck` reports forbidden key (`model` or `effort`), passes when forbidden keys are absent, skips missing files, handles multiple forbidden keys.
  - integration: `tests/checker/test_integration.py` verifies every active checker rule fires on a synthetic broken plugin and `uv run python -m checker .` passes on the real repository; `uv run pytest -q`, `ruff`, `complexipy`, and `checker.version_raise origin/main` all pass.
  - interactions: file with both a missing required key and a present forbidden key reports both violations.
- References: core.md, clean-code.md, pragmatic-engineering.md, testing.md, stacks/python.md.
- Complexity: normal. Depends on: Task 1, Task 2, Task 3, Task 4.

### Task 6 — Update repository documentation (`README.md`, `docs/ARCHITECTURE.md`, `CLAUDE.md`)  `[ ]`
- Goal: Bring user and contributor documentation into alignment with v2.0.0 opt-in loading, tierless build, strict plan review, automatic model and effort selection, no standing answer, and `finish-development-branch`.
- Spec: G1, G2, G3, G4, G5, G6, AC1, AC5, AC9.
- Size: ~190 lines.
- Files: modify `README.md`, `docs/ARCHITECTURE.md`, `CLAUDE.md`.
- Design:
  - `README.md`: update overview diagram and text (remove tier table, standing answer section, always-on output style notes, and Phase 5 model confirmation prompt); document opt-in usage, unified build flow, mandatory plan review, automatic subagent model and effort selection (including gateway alias mapping and session inheritance), and the 4 skills (`craft:build`, `craft:debug`, `craft:scout`, `craft:finish-development-branch`); update Antigravity expected skill count (`4 skills and 0 rules`) and repository layout.
  - `docs/ARCHITECTURE.md`: update Parts diagram and table (no always-on text; 4 skills), How a run goes (unified flow, no tiers, no standing answer, Phase 6 hands off to `finish-development-branch` with single reviewer), Where state lives, Checker, and Decisions table.
  - `CLAUDE.md`: remove outdated reminder about "the always-on text has two copies that change together" and update `claude/` / `rules/` summary; add `uvx complexipy` check note if helpful while keeping CLAUDE.md concise.
  - Write all modified documentation sections in ASD-STE100.
- Pattern: none needed.
- Test cases:
  - unit: `uv run python -m checker .` passes (verifying all relative links in `README.md`, `docs/ARCHITECTURE.md`, `CLAUDE.md` resolve cleanly).
  - integration: verify no stale references to `rules/AGENTS.md`, `output-styles`, `standing-answer`, `phases/small.md`, or `trivial`/`small`/`full` tiers remain in active docs.
  - interactions: none (documentation only).
- References: core.md.
- Complexity: normal. Depends on: Task 5.

## Coverage

| Spec item | Task |
|---|---|
| G1, R1, R2, R3, AC1, AC2 | Task 1, Task 2, Task 4, Task 5, Task 6 |
| G2, R4, R5, R6, R7, AC3, AC4 | Task 2, Task 5, Task 6 |
| G3, R13, R14, R15, AC7 | Task 1, Task 3, Task 5, Task 6 |
| G4, R8, AC5 | Task 2, Task 3, Task 5, Task 6 |
| G5, R10, R11, R12, AC6 | Task 1, Task 2, Task 3, Task 4, Task 5, Task 6 |
| G6, R9, R16, R17, R18, R19, AC8, AC9, AC10 | Task 1, Task 2, Task 3, Task 4, Task 5, Task 6 |

## Plan review

Pending plan review.
