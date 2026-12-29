# Opt-in craft, tierless build, and single-reviewer branch finish

Date: 2026-12-29. Branch: feat/opt-in-and-branch-finish. Status: approved.

## Context

In version 1.7.0, craft loads an always-on rule in every session (`claude/output-styles/craft.md` and `rules/AGENTS.md`). That rule overrides the host output style and routes every code edit into `craft:build`.

Measurements across 8 local runs (195 subagents) show five workflow problems:

- Routine cleanups and small edits entered `craft:build` and paid full planning and review overhead.
- Whole-branch review ran two reviewers in parallel (`craft:reviewer` and the built-in `code-review` skill), doubling latency and splitting bug hunting from specification checks.
- `claude/agents/reviewer.md` hardcoded `model: sonnet`, so branch reviews that omitted `model` silently ran on Sonnet instead of inheriting the session model.
- A separate pre-review minor-fix pass dispatched large builders before branch review, duplicating work done in the post-review fix round.
- Subagent tasks frequently exceeded the 450-line builder cap (`STATUS: partial`), while internal `docs/dev/` prose nits accounted for many minor findings.

In addition, tier selection (`trivial`, `small`, `full`) and the standing-answer prompt added unnecessary gates once small edits stopped entering `craft:build`.

## Goals and non-goals

G1 Make craft opt-in so the host agent decides when to load it for substantial tasks or non-trivial debugging.
G2 Unify `craft:build` into one tierless workflow with stronger planning and plan review for first-pass implementation quality.
G3 Extract whole-branch review and pull-request finishing into a standalone `finish-development-branch` skill with one comprehensive reviewer.
G4 Remove the standing-answer feature and its Phase 5 and Phase 6 prompts.
G5 Automate subagent model and thinking effort selection across all skills, and fix session model inheritance.
G6 Reduce execution and finishing overhead using findings from measured runs while keeping `run_report` compatible.

Non-goals:

- Changing `run_report` cost math or history schema.
- Rewriting the engineering principle files under `skills/build/references/`.
- Merging pull requests automatically.

## Business rules

### Opt-in loading

R1 Remove `claude/output-styles/craft.md`, `rules/AGENTS.md`, and the `outputStyles` entry in `.claude-plugin/plugin.json`.
R2 Each skill `SKILL.md` states clear opt-in triggers in its single-line `description` (at most 50 words):

- `build`: substantial, multi-file, cross-component, or ambiguous features and refactors (not small edits or routine cleanups).
- `debug`: non-trivial bugs, failing or flaky tests, and regressions whose root cause is not immediately obvious.
- `scout`: broad multi-file exploration or flow tracing.
- `finish-development-branch`: whole-branch review, verification, and pull-request creation for any finished task branch.

R3 Each skill that dispatches subagents or asks questions carries its own concise harness action mapping for Claude Code and Antigravity.

### Unified build workflow and strict plan review

R4 Remove tier selection (`trivial`, `small`, `full`), the trivial section of `skills/build/SKILL.md`, and `skills/build/phases/small.md`.
R5 Every `craft:build` run follows one sequence: Discovery, Design (gate), Spec on a feature branch (gate), Plan and Plan Review (gate), Execute (mode gate), and Finish.
R6 The plan scales its task count naturally to the complexity of the spec, from one task upward. Tasks split by responsibility (one reviewable commit per responsibility), not by a 300-line or 450-line cap; remove the 300-line plan rule and the 450-line builder size cap.
R7 Plan review runs on every plan before user approval. `skills/build/phases/4-plan.md` and `skills/build/briefs/plan-reviewer.md` require complete coverage so implementation succeeds on the first pass without post-implementation fix waves:

- Every spec goal, rule, and acceptance criterion maps to concrete tasks and tests.
- Every data writer, caller, and external contract is identified and covered or excluded with a reason.
- Error paths, boundary inputs, concurrency or lifecycle races, and configuration or authorization wiring are explicit.
- Tasks have clear single responsibilities with complete, concrete file paths, signatures, and test cases.

R8 Remove the standing-answer feature completely, including `skills/build/phases/standing-answer.md` and all standing-answer prompts and references. When a builder needs a decision, a plan is wrong, or two fix rounds fail, craft stops and asks the user.
R9 `craft:debug` handles localized fixes directly (steps 7 to 9) and hands off to `craft:build` only when the root cause needs a larger multi-component change, or returns the root cause to an active build task.

### Automatic subagent model and effort selection

R10 Remove hardcoded `model` and `effort` from `claude/agents/builder.md`, `claude/agents/reviewer.md`, and `claude/agents/scout.md` (or use `model: inherit` only if `claude plugin validate .` requires a `model` key).
R11 Skills choose subagent model and effort automatically without asking the user at Phase 5:

- Scout fast (locate or list): `haiku`, effort `low`.
- Scout balanced (trace a flow): `sonnet`, effort `medium`.
- Scout strongest (root cause or architecture): `opus`, effort `high`.
- Builder normal task: `sonnet`, effort `medium`.
- Builder `complex` task: `sonnet`, effort `high`.
- Reviewer normal task or part: `sonnet`, effort `medium`.
- Reviewer `complex` task or part: `opus`, effort `high`.
- Plan reviewer: `opus`, effort `high`.
- Whole-branch reviewer: inherit the session model (omit `model`), or use `opus` when the session runs on Haiku or Sonnet, at effort `xhigh`.

R12 When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`, omit `model` so the forced environment model runs, and keep passing `effort`. On Antigravity, omit both `model` and `effort`.

### Standalone finish-development-branch skill

R13 Create `skills/finish-development-branch/SKILL.md` and `skills/finish-development-branch/briefs/branch-reviewer.md` as a standalone skill usable directly on any branch or via `skills/build/phases/6-finish.md`.
R14 `finish-development-branch` dispatches one single branch reviewer and never invokes the built-in `code-review` skill. The single reviewer combines:

- Adversarial bug hunting: trace concrete failure scenarios (`input or state -> wrong output or crash`) across null, empty, and boundary inputs, error and recovery paths, async or concurrency races, resource cleanup, state lifecycle and staleness, configuration and authorization wiring, caller and contract breakage, and UI or accessibility regressions.
- Self-verification: re-read the cited code and callers before reporting to remove false positives, and mark unconfirmable leads `(unverified)`.
- Spec traceability and whole-branch coherence (when a spec or plan exists): trace every goal, rule, and acceptance criterion to code and tests, and flag cross-task duplication, dead code, dependency direction violations, and multi-repo contract mismatches.
- Project rules and plugin references: enforce repository rule files (project rules win) and applicable craft references.
- Documentation scope: skip prose and ASD-STE100 nits on internal `docs/dev/` spec and plan files, while still auditing user-facing docs and pull-request descriptions.

R15 `finish-development-branch` drops the separate pre-review minor-fix pass. Recorded minor findings from plan commits are fixed together with branch-review findings in the single post-review fix round.

### Execution resilience and run-analysis improvements

R16 Broaden native-mode recommendation in `skills/build/phases/5-execute.md`: recommend native mode when tasks build on each other, share files, or form a small or medium plan with few `complex` tasks.
R17 Add a recovery rule for empty or truncated subagent output (missing `STATUS:` or `VERDICT:`): retry once with the same dispatch block, then stop and report to the user.
R18 Handle non-git directories cleanly in `build` and `finish-development-branch` by skipping branch creation, commit-range diffs, push, and pull-request steps while still reviewing changed files.
R19 Suggest starting a fresh session after finishing a branch to prevent multi-spec context bloat.

## Architecture

```mermaid
classDiagram
    class PluginManifest {
        +version: "2.0.0"
        +agents: list~Path~
    }
    class BuildSkill {
        +phases: Discovery..Finish
        +briefs: builder, reviewer, plan-reviewer
        +references: core, principles, stacks
        +scripts: run_report
        +delegateFinish()
    }
    class FinishBranchSkill {
        +briefs: branch-reviewer
        +verifyChecks()
        +reviewBranch()
        +fixAndReReview()
        +openPullRequest()
    }
    class DebugSkill {
        +references: techniques
        +fixLocalized()
        +handoffLarge()
    }
    class ScoutSkill {
        +brief: brief.md
        +dispatchByTier()
    }
    class CheckerConfig {
        +REQUIRED_FILES: list~Path~
        +REQUIRED_FRONTMATTER: dict
        +BUDGETS: list~Budget~
        +build_checks() list~Check~
    }
    PluginManifest --> BuildSkill
    PluginManifest --> FinishBranchSkill
    PluginManifest --> DebugSkill
    PluginManifest --> ScoutSkill
    BuildSkill ..> FinishBranchSkill : Phase 6 handoff by skill name
    DebugSkill ..> BuildSkill : large redesign handoff
    CheckerConfig ..> PluginManifest : validates
    CheckerConfig ..> BuildSkill : validates
    CheckerConfig ..> FinishBranchSkill : validates
```

Each skill folder stands alone and contains only relative links within its own directory. `skills/build/phases/6-finish.md` hands off to `craft:finish-development-branch` by skill name and passes absolute paths for the spec, plan, references, and `run_report` script when present.

## Contracts

### Manifest (`.claude-plugin/plugin.json`)
- `version`: `"2.0.0"`
- `agents`: `["./claude/agents/scout.md", "./claude/agents/builder.md", "./claude/agents/reviewer.md"]`
- `outputStyles`: removed.

### Agent frontmatter (`claude/agents/*.md`)
- Required keys: `name`, `description`, `tools` (plus `omitClaudeMd: true` and `maxTurns: 40` on `scout.md`).
- `model` and `effort`: omitted unless `claude plugin validate .` requires `model: inherit`.

### Branch reviewer dispatch block (`finish-development-branch`)
- Preserves `ROLE: reviewer`, `SCOPE: branch`, `WORKDIR:`, `DIFF: <base_hash>..<head_hash>`, and optional `SPEC:`, `PLAN:`, `REFS:`, `REPOS:`, `FINDINGS:` so `skills/build/scripts/run_report/dispatch.py` classifies it as `Role.BRANCH_REVIEW`.
- Drops `BUG_HUNT: yes | no` because adversarial bug hunting is always enabled.
- Report format: one line per finding (`<path>:<line> — blocker|major|minor — <category>: <problem> — <fix>`), optional `REFS READ:` when `REFS` was passed, then `VERDICT: approve | changes-required`.

### Checker (`checker/config.py`)
- Removes `AlwaysOnParityCheck`, `RULES_PATH`, `OUTPUT_STYLE_PATH`, `outputStyles` from `CLAUDE_MANIFEST_PATH_KEYS`, `phases/small.md`, and `phases/standing-answer.md`.
- Adds `skills/finish-development-branch/SKILL.md` (budget 120 lines) and `skills/finish-development-branch/briefs/branch-reviewer.md` (budget 80 lines) to `REQUIRED_FILES` and `BUDGETS`.
- Updates `AGENT_FRONTMATTER` so `model` and `effort` are no longer required on agent files.

## Error handling

- `NO BRIEF` reply from any subagent: stop and direct the user to allow reads of the plugin folder in settings.
- Empty or truncated subagent output without `STATUS:` or `VERDICT:`: dispatch once more with the same block; on a second failure, stop and report the failure.
- Invalid or unavailable model alias: report the failing alias (or `CLAUDE_CODE_SUBAGENT_MODEL` when forced) and ask the user; do not guess a replacement.
- Non-git directory: skip git-only steps (branching, commit hashes, push, pull request) and review changed files directly.
- Remaining blocker or major finding after the single branch re-review: stop and offer one more fix round, accept the open findings, or stop.

## Acceptance criteria

AC1 `.claude-plugin/plugin.json` has `version` `"2.0.0"` and no `outputStyles` key; `claude/output-styles/craft.md` and `rules/AGENTS.md` are absent; `CHANGELOG.md` has a `2.0.0` entry.
AC2 All four skills (`build`, `debug`, `scout`, `finish-development-branch`) have valid single-line descriptions under 50 words expressing opt-in usage, and inline harness action mappings where needed.
AC3 `skills/build/SKILL.md` has no tier choice or trivial flow, and `skills/build/phases/small.md` is absent.
AC4 `skills/build/phases/4-plan.md`, `skills/build/briefs/plan-reviewer.md`, and `skills/build/briefs/builder.md` enforce full first-pass coverage (writers, callers, contracts, error paths, edge cases, concurrency/lifecycle, auth/config wiring) and contain no 300-line or 450-line task size cap.
AC5 `skills/build/phases/standing-answer.md` is absent and no active skill, phase, brief, checker config, or documentation file offers standing answer.
AC6 `claude/agents/{builder,reviewer,scout}.md` do not pin a concrete `model` or `effort`; skills specify automatic model and effort selection with no Phase 5 model prompt.
AC7 `skills/finish-development-branch/SKILL.md` and `skills/finish-development-branch/briefs/branch-reviewer.md` exist, keep all relative links inside their folder, use one single comprehensive reviewer (adversarial bug hunt, self-verification, spec traceability, whole-branch coherence, project rules/refs, no `docs/dev/` prose nits), fold recorded minors into the post-review fix round, and never invoke built-in `code-review`.
AC8 `skills/build/phases/6-finish.md` delegates to `craft:finish-development-branch`, and `skills/build/phases/5-execute.md` includes broadened native recommendation and empty-report retry rules.
AC9 `uv run pytest -q`, `uv run python -m checker .`, `uvx ruff check checker tests skills/build/scripts`, `uvx complexipy checker tests skills/build/scripts --max-complexity-allowed 15`, `claude plugin validate .`, and `uv run python -m checker.version_raise origin/main` all pass.
AC10 Existing `run_report` tests pass unchanged, and branch review dispatch blocks remain parseable as `Role.BRANCH_REVIEW`.

## Test strategy

- Unit and integration tests (`uv run pytest -q`): update `tests/checker/` for the removed parity check, updated agent frontmatter expectations, removed phase files, and new `finish-development-branch` skill checks; keep all `tests/run_report/` tests green.
- Static checks: `uv run python -m checker .`, `uvx ruff check checker tests skills/build/scripts`, `uvx complexipy checker tests skills/build/scripts --max-complexity-allowed 15`, `claude plugin validate .`, and `uv run python -m checker.version_raise origin/main`.
- Behavioral check: test opt-in routing (a small edit vs. a large feature request) and `claude plugin validate .` with the updated agent frontmatter in a scratch directory per `CONTRIBUTING.md`.

## Open questions

None.
