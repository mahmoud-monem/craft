# craft

An opt-in development workflow plugin for Claude Code and Google Antigravity.

craft guides substantial coding tasks and non-trivial debugging through a gated flow. To keep token use low, a session loads a skill, phase file, or reference only when needed.

## Opt-in usage

craft does not install an always-on rule or replace your output style. The host agent reads each skill description and decides when to load craft:

- Load `craft:build` for substantial, multi-file, cross-component, or ambiguous features and refactors.
- Load `craft:debug` for non-trivial bugs, failing or flaky tests, and performance regressions.
- Load `craft:scout` for broad searches or flow tracing across many files.
- Load `craft:finish-development-branch` when any task branch is ready for whole-branch review and a pull request.

Handle small edits, renames, and routine cleanups directly without loading craft.

## What `craft:build` does

```
discovery -> design [gate] -> spec [gate] -> plan + plan review [gate]
  -> choice of execution mode [gate]
  -> execute (test first, fresh review of each task or part)
  -> finish-development-branch (single reviewer, one fix round, pull request)
```

Every gate waits for your explicit approval. There is no tier selection: every `craft:build` run follows this single flow and scales its task count naturally to the spec's complexity.

State lives in files on the feature branch: `spec.md`, `plan.md`, ticked tasks, parts, and part reviews. A new session resumes from them.

craft never merges. It pushes and opens a pull request only after you confirm.

### Execution modes

After you approve the plan, craft offers two execution modes and recommends one from your plan. In both modes, a fresh subagent reviews the work. A new session that resumes the plan asks again so you can switch modes.

| Mode | Who builds | What is reviewed | Pick it when |
|---|---|---|---|
| Native | Your session, with its own model | Each part of the plan | Tasks build on each other, change the same files, or form a small or medium plan with few `complex` tasks |
| Subagent-driven | A new builder subagent per task | Each task | Most tasks are independent or many are `complex` |

A plan groups consecutive tasks of one repository into parts of at most eight tasks, after which something works on its own. A plan with one part skips part review and uses the whole-branch review instead. Tasks split by responsibility (one reviewable commit per responsibility), not by a fixed line limit.

Fix limits:

- Each task (or each part in native mode) gets at most two fix rounds; then craft stops and asks you.
- Whole-branch review findings and recorded minor findings get one combined fix round.
- When that fix round closes a blocker or major finding, one re-review follows. If a blocker or major finding remains, craft stops and asks whether to run one more round, accept the findings, or stop.
- Each failed real-service check gets at most two fixes.

### Plan review

Before you approve any plan, a fresh `opus` reviewer (`effort: high`) audits the plan against the real code. It checks:

- spec coverage;
- data writers and direct callers;
- external contracts;
- error and boundary paths;
- concurrency and lifecycle;
- auth and config wiring;
- interactions and stated facts.

craft verifies each finding against the code, updates the plan, and asks any question that changes the spec. It then reports what changed before the gate.

### Whole-branch finish (`craft:finish-development-branch`)

`craft:finish-development-branch` runs either standalone on any branch or as Phase 6 of `craft:build`. It runs full tests, lint, and type checks, then dispatches one comprehensive branch reviewer at `effort: xhigh`. That single reviewer combines:

- Adversarial bug hunting with concrete failure scenarios and a mandatory self-verification pass.
- Spec traceability and whole-branch coherence (when a spec or plan exists).
- Project rules and applicable craft references, skipping prose nits on internal `docs/dev/` spec and plan files.

Recorded minor findings from plan commits are fixed together with branch-review findings in one fix round. After opening the pull request, craft suggests starting a fresh session for your next task.

### Real-service checks

Behavior covered in tests only by a fake service, fake model, or no real rendering gets a row in `## Real-service checks`. craft checks required keys by presence only and never prints secret values. While any check is open, the pull request opens as a draft (or starts with `WIP` where drafts are unavailable) and lists the open checks first. A passed check re-opens if a later commit changes what it tested. Approving the draft covers marking it ready once the last open check passes and all code fixes are pushed.

### Several repositories

A change can span several git repositories. The home repository holds the spec, plan, and ticks. Every other repository uses the same branch name and stores the home path in `branch.<name>.craft-home`. `craft:finish-development-branch` dispatches one reviewer per repository (checking cross-repo contracts field by field) and opens linked pull requests in merge order.

To grant Claude Code access to other checkouts, run `/add-dir <checkout>` or start with `claude --add-dir <checkout>`.

## Automatic subagent models and effort

Skills choose subagent models and reasoning effort automatically without prompting at Phase 5. Agent files under `claude/agents/` do not hardcode `model` or `effort`.

| Role | Normal | `complex` / strongest |
|---|---|---|
| Scout (`craft:scout`) | fast `haiku`/`low`, balanced `sonnet`/`medium` | strongest `opus`/`high` |
| Builder | `sonnet` / `medium` | `sonnet` / `high` |
| Task or part reviewer | `sonnet` / `medium` | `opus` / `high` |
| Plan reviewer | `opus` / `high` | `opus` / `high` |
| Branch reviewer | inherit session model (or `opus` if session is Haiku/Sonnet) / `xhigh` | same |

### Models behind a gateway

Claude Code resolves each alias (`haiku`, `sonnet`, `opus`, `fable`) through environment variables in `~/.claude/settings.json`:

```json
{
  "env": {
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "<model name your gateway serves>"
  }
}
```

The variables are `ANTHROPIC_DEFAULT_HAIKU_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL`, `ANTHROPIC_DEFAULT_OPUS_MODEL`, and `ANTHROPIC_DEFAULT_FABLE_MODEL`. When a subagent omits `model` and `CLAUDE_CODE_SUBAGENT_MODEL` is unset, it inherits your main session's model, including non-Claude models. Two exceptions apply to the branch reviewer:

- On a Haiku or Sonnet session, the branch reviewer passes `opus` explicitly.
- When `CLAUDE_CODE_SUBAGENT_MODEL` is set without `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`, the branch reviewer passes the session model's alias (or `opus`) explicitly so `CLAUDE_CODE_SUBAGENT_MODEL` does not downgrade the review.

To force every subagent onto one model, set:

```json
{
  "env": {
    "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1",
    "CLAUDE_CODE_SUBAGENT_MODEL": "sonnet"
  }
}
```

Skills detect `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`, omit `model`, and continue passing `effort`. On Antigravity, the session model runs for every subagent.

## Run numbers

The final report of a `craft:build` run prints run metrics via `skills/build/scripts/run_report`. To run it directly (Python 3.11+, standard library only, Claude Code transcripts only):

```bash
python3 skills/build/scripts/run_report <plan file>
```

The report prints these metrics:

- execution mode;
- wall, agent, asleep, and waiting hours;
- list-price costs by role;
- task or part review counts;
- added lines (excluding lock files, snapshots, generated files, fixtures, JSON, CSV, and SVG).

Subagent-mode reports still print the count of tasks above 300 lines only so you can compare runs across versions. Unknown values display as unknown, never zero. Each run writes or updates one sanitized line in `craft/runs.jsonl` inside your Claude config folder. It stores no code, no paths, and no conversation text, and sends nothing over the network. Pass `--no-history` to skip updating that file.

## Skills

| Skill | Purpose |
|---|---|
| `craft:build` | Gated workflow for substantial tasks: discovery, design, spec, plan + plan review, execution, and finish |
| `craft:debug` | Systematic debugging: reproduce, prove root cause, regression test first, fix at the root |
| `craft:scout` | Read-only investigators for broad multi-file searches, with automatic model and effort tiers |
| `craft:finish-development-branch` | Whole-branch verification, single comprehensive reviewer, one fix round, and pull-request creation |

## Principles it applies

Code is written and reviewed against bundled references: clean code, SOLID and OOP, clean architecture, design patterns (for present problems only), pragmatic engineering, testing, REST APIs, backend practice, git and GitHub practice, and agent design. Stack references load only when the project manifest lists that stack.

## Install

### Claude Code

```bash
claude plugin marketplace add mahmoud-monem/craft
claude plugin install craft@craft
```

Update:

```bash
claude plugin marketplace update craft
claude plugin update craft@craft
```

An update arrives only when the version of craft changes. The [changelog](CHANGELOG.md) says what changed.

Disable, enable, or remove:

```bash
claude plugin disable craft@craft
claude plugin enable craft@craft
claude plugin uninstall craft@craft
claude plugin marketplace remove craft
```

#### Permission to read the plugin's files

In `default` and `acceptEdits` permission modes, add this allow rule to `~/.claude/settings.json` so subagents can read briefs and references:

```json
{
  "permissions": {
    "allow": ["Read(~/.claude/plugins/cache/craft/**)"]
  }
}
```

For a local clone, use that clone's path instead. When a subagent replies `NO BRIEF`, this rule is missing.

### Google Antigravity

Clone the repository into Antigravity's plugin folder (keep the folder name `craft`):

```bash
git clone https://github.com/mahmoud-monem/craft.git ~/.gemini/config/plugins/craft
```

Verify with `~/.gemini/bin/agy plugin list`; it lists `craft (enabled)` with its four skills. Update with `git -C ~/.gemini/config/plugins/craft pull` and remove with `rm -rf ~/.gemini/config/plugins/craft`.

## Repository layout

```
.claude-plugin/                    Claude Code manifest and marketplace file
.antigravity-plugin/               Antigravity manifest
claude/agents/                     Claude Code subagent definitions (no pinned model or effort)
skills/
  build/                           Gated workflow, phase files, briefs, references, scripts/run_report/
  debug/                           Systematic debugging process and technique catalog
  finish-development-branch/       Standalone whole-branch finish skill and single branch-reviewer brief
  scout/                           Read-only investigator dispatch rules and brief
checker/, tests/                   Plugin structure and version checks; tests for checker and run_report
docs/ARCHITECTURE.md               Plugin architecture and design decisions
docs/dev/                          Specs and plans for this repository
CHANGELOG.md, CONTRIBUTING.md      Release history and contributor guide
```

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). See [CHANGELOG.md](CHANGELOG.md) for release notes.

## License

MIT. See [LICENSE](LICENSE).
