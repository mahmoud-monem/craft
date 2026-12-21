# Runtime model choice for builder and reviewer

Date: 2026-12-21. Branch: feat/runtime-model-choice. Status: approved.

## Context and goal

Phase 5 dispatches the builder on the balanced tier (`sonnet`) and on the strongest tier (`opus`) for a task marked `complex`, and the reviewer the same way. On a machine whose Claude Code reaches its models through a gateway (LiteLLM in front of Vertex AI), the owner saw builders run on Opus where Sonnet or a cheaper gateway model would do.

Facts checked on 2026-12-21, from the Claude Code documentation and headless probes on the owner's machine:

- A dispatch's `model` takes an alias only: `haiku`, `sonnet`, `opus` or `fable`. It wins over the agent file's `model` and over `CLAUDE_CODE_SUBAGENT_MODEL`: with that variable set, an `opus` dispatch still ran on Opus.
- `ANTHROPIC_DEFAULT_<ALIAS>_MODEL` changes the model an alias resolves to: with `ANTHROPIC_DEFAULT_OPUS_MODEL` set to Sonnet's ID, an `opus` dispatch ran on Sonnet. The value may be any name the gateway serves.
- The remap also moves a main session started with that alias: with `ANTHROPIC_DEFAULT_SONNET_MODEL=claude-haiku-5-5`, a session started with `--model sonnet` ran on Haiku, and one started with `--model claude-sonnet-5-5` ran on Sonnet.
- The remap does not apply to an alias of the main session's own model family: that alias runs on the session's model. With `ANTHROPIC_DEFAULT_SONNET_MODEL=claude-haiku-5-5`, a `sonnet` dispatch ran on Haiku under a Haiku or an Opus main session, and on Sonnet under a Sonnet main session. Found by the AC2 trial; the plan changed on 2026-12-21 and passed its gate again.
- `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` with `CLAUDE_CODE_SUBAGENT_MODEL` puts every subagent on that model; the dispatch can then pass no model.
- An agent file may name a full model ID. An unknown name fails loudly: "There's an issue with the selected model". A file added during a headless session was not picked up, so agent files written at runtime are not used.

Goal: in phase 5, craft reads which model each alias points to on the current machine and proposes the builder's and the reviewer's model from those, inside the mode gate.

## Rules and acceptance criteria

R1 At the start of phase 5 on Claude Code, read what each alias points to: `ANTHROPIC_DEFAULT_<ALIAS>_MODEL` when set, otherwise the alias's standard Claude model. An alias of the session's own model family runs on the session's model.
R2 Propose one builder alias and one reviewer alias per task complexity, each with a one-line reason. Default proposal: the builder runs on the cheapest model that is strong at agentic coding (Sonnet class); the reviewer runs on the alias of the strongest Claude model the session can place, normally `opus`, for a task marked `complex`, and on the builder's model otherwise (changed on 2026-12-21 after the branch review, with the owner's approval). `fable` only when the user picks it.
R3 The proposal is part of the mode-gate question: one gate, no extra round. The user may pick other aliases. In inline mode only the reviewer's model is proposed.
R4 An alias that points to a name the orchestrator cannot place: say so and ask what it is. Never guess its class.
R5 A non-Claude model runs as builder only when the user picks it, and the proposal warns that Claude Code supports only Claude models and that the gateway translates every tool call.
R6 On resume, ask again. The plan does not store the choice.
R7 Fix rounds use the builder's model; re-reviews use the reviewer's model.
R8 A dispatch that fails because its model does not exist: report it and ask for another pick. No silent retry on another model.
R9 When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`, every subagent runs on `CLAUDE_CODE_SUBAGENT_MODEL`: say so and propose no models.
R10 Antigravity offers no model choice: the step is skipped there. The phase 6 branch reviewer stays on the session's own model.
R11 Report a subagent's model only as the alias dispatched. The session cannot see which model ran.

AC1 With `ANTHROPIC_DEFAULT_SONNET_MODEL=claude-haiku-5-5`, the phase 5 mode gate shows that `sonnet` points to that model and proposes builder and reviewer aliases with reasons.
AC2 With the main session on Sonnet and `ANTHROPIC_DEFAULT_OPUS_MODEL=claude-haiku-5-5`, a builder dispatched on the `opus` alias at the user's pick runs on Haiku, as the subagent's model in the event stream shows, and the session reports the alias, not a model it cannot see.
AC3 With no alias variable set, the proposal is: builder `sonnet`; reviewer `opus` for a `complex` task, `sonnet` otherwise.
AC4 The README tells a machine behind a gateway how to map an alias to a gateway model, that an alias of the main session's own family runs on the session's model, and how to put every subagent on one model.
AC5 `uv run pytest -q` and `uv run python -m checker .` pass, and `claude plugin validate .` reports no error.

## Design

No class or interface changes: the change is skill prose, the always-on text and the README. The checker code stays as it is.

- `skills/build/phases/5-execute.md`, section 1: before the mode question, run `printenv | grep -E '^(ANTHROPIC_DEFAULT_[A-Z]+_MODEL|CLAUDE_CODE_SUBAGENT_MODEL(_FORCE)?)='`, which prints model names only, never a key. The mode question carries the proposal of R2 to R5 and R9. Section 3: the model line names the aliases chosen at the gate (R7). Section 4: R8.
- `rules/AGENTS.md` and `claude/output-styles/craft.md` (bodies must stay equal): the dispatch line says that a skill may name the alias, and keeps the tier map for the scout. The file stays at 40 lines.
- `README.md`: a section "Models behind a gateway" under the Claude Code install, with a `settings.json` `env` example.

Rejected: plugin options in `/config` (their values are limited to the four aliases too), and agent files written at runtime (not picked up in the probe; they write into the user's configuration).

## Commands and conventions

- Tests: `uv run pytest -q`. Structure: `uv run python -m checker .`. Manifest: `claude plugin validate .`.
- Trials: headless `claude -p` sessions in a scratch repository, with this checkout loaded by `--plugin-dir` and the installed `craft@craft` disabled for the session through `--settings`.
- Conventional Commits; commit message bodies say why. Prose follows the house style: short imperative sentences, one idea each.
- Line budgets: phase files 120 lines, `rules/AGENTS.md` 40 lines.

## Tasks

### Task 1 — Model choice in the phase 5 mode gate  `[x]`
- Goal: phase 5 reads the alias targets and proposes the builder's and the reviewer's model inside the mode gate.
- Spec: R1–R11, AC1–AC3, AC5.
- Files: modify `skills/build/phases/5-execute.md`, `rules/AGENTS.md`, `claude/output-styles/craft.md`.
- Design: section 1 gains the discovery command and the proposal; section 3's model line and section 4's failure rule change; the dispatch line of the always-on text names the skill's alias first.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes (line budgets, links, always-on parity); `uv run pytest -q` passes.
  - integration: before the change, a resumed session at phase 5 with `ANTHROPIC_DEFAULT_SONNET_MODEL=claude-haiku-5-5` shows a mode gate with no model proposal (red). After the change, the same session shows the mapping and a proposal (AC1); with `ANTHROPIC_DEFAULT_OPUS_MODEL=claude-haiku-5-5` and the builder picked on `opus`, the builder's subagent runs on Haiku and the report names the alias (AC2). With no variable set, the proposal matches AC3.
- References: core.md.
- Complexity: normal. Depends on: none.

### Task 2 — README section for machines behind a gateway  `[x]`
- Goal: the README explains how to map an alias to a gateway model and how to force one model for every subagent.
- Spec: AC4, AC5.
- Files: modify `README.md`.
- Design: a `#### Models behind a gateway` section after "Permission to read the plugin's files", with a `settings.json` example that sets `ANTHROPIC_DEFAULT_SONNET_MODEL` to a gateway model name, the force switch, the note that an alias remap also changes a main session started with that alias, and the rule that an alias of the main session's own family runs on the session's model.
- Pattern: none needed.
- Test cases:
  - unit: the checker passes (links, portable paths).
  - integration: none; the variables' behavior was probed on 2026-12-21 and is listed under Context.
- References: core.md.
- Complexity: normal. Depends on: 1.

## Trial results

Headless sessions on 2026-12-21, in a scratch repository paused at phase 5 with one normal and one complex task, with this branch's craft loaded and the main session on Sonnet unless noted:

- Red, before Task 1, with `sonnet` remapped to Haiku (main session started with `--model sonnet`, so it ran on Haiku too): the mode gate asked only for the mode.
- AC1, `sonnet` remapped to Haiku: the gate named the mapping and proposed aliases with reasons. The first wording proposed `sonnet` with a warning; after the builder rule said "Sonnet class or stronger", it proposed `opus`. Both runs predate R1's family rule: under the final text, `sonnet` runs on the session's Sonnet and is the builder pick.
- AC2, first attempt, `sonnet` remapped to Haiku: a builder dispatched on `sonnet` ran on Sonnet, the session's own family, and the session claimed Haiku. This led to the plan change, R1's family rule and R11.
- AC2, `opus` remapped to Haiku, builder picked on `opus`, reviewer on `sonnet`: the builder ran on Haiku, the reviewer on Sonnet, and the report named the aliases (`opus`, `sonnet`), not models.
- AC3, no remap: the gate recommended inline and proposed reviewers `sonnet` for the normal task and `opus` for the complex one.
- After the branch review's fixes, `opus` remapped to Haiku: the gate offered the builder alias `sonnet` with the subagent-driven option and proposed `sonnet` for the complex task's review, because `opus` pointed to a weaker model.
