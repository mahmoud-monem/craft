# craft

A personal development workflow plugin for Claude Code and Google Antigravity.

It takes a coding task through a gated flow: brainstorm, design, spec, plan, test-driven execution, review, pull request. To keep token use low, a session loads a phase file or a reference only when a step needs it.

## What it does

```
business brainstorm → design brainstorm → design report [gate]
  → spec [gate] → plan + code-level decisions [gate]
  → choice of execution mode [gate]
  → execute (test first, one fresh reviewer per task)
  → whole-branch review → pull request
```

Every gate waits for an explicit approval. The workflow proposes a tier for each task, and you confirm or override it.

| Tier | When | Flow |
|---|---|---|
| trivial | At most 2 files, no design decision | Test first when behavior changes, then tests, lint, type check and a check of the diff against the core rules |
| small | One component (in each repository), at most 3 tasks in total. Several repositories only when none depends on an interface that another one changes | One brainstorm round, design report [gate], one combined spec-and-plan file [gate], choice of execution mode [gate], execution, review, pull request |
| full | Anything larger or ambiguous | Every phase above |

State lives in files on the feature branch: the spec, the plan and its ticked tasks. A new session resumes from them.

The workflow never merges. It pushes and opens a pull request only after you confirm.

### Several repositories

A change can span several git repositories, such as a backend and its frontend. The repository where you start is the home: it holds the spec, the plan and the ticks. Every repository gets a branch with the same name, its own branch review and its own pull request. The pull requests link each other and state the merge order. Each branch reviewer also compares the contracts between the repositories.

You can resume from any of the checkouts. The branch in every other repository remembers the home in its git config (`branch.<name>.craft-home`), on this machine only.

Claude Code asks before it works outside the folder it started in. To allow the other checkouts, run `/add-dir <checkout>`, or start with `claude --add-dir <checkout>`.

## Skills

| Skill | Purpose |
|---|---|
| `craft:build` | The workflow itself: tiers, phases, gates, resume |
| `craft:debug` | Systematic debugging: reproduce, find the root cause with evidence, regression test first, then fix |
| `craft:scout` | Dispatches read-only investigators, on a model sized to the question |

The plugin also carries an always-on rule that routes work to these skills and keeps chat replies terse.

## Principles it applies

Code is written and reviewed against the plugin's own references: clean code, SOLID and OOP, clean architecture, design patterns (only where a present problem justifies one), pragmatic engineering, testing, REST APIs, backend practice, git and GitHub practice, and agent design.

Stack references are loaded only when the project uses that stack: TypeScript, NestJS, React, Next.js, Angular, Jest and Vitest, Python with pytest, FastAPI, Google ADK, Vercel AI SDK.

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

Turn it off and on again without removing it:

```bash
claude plugin disable craft@craft
claude plugin enable craft@craft
```

Remove:

```bash
claude plugin uninstall craft@craft
claude plugin marketplace remove craft
```

While the plugin is enabled, its output style replaces the one you selected. That is how the always-on rule is delivered.

#### Permission to read the plugin's files

The skills read their phase files, briefs and references from the plugin's folder, which is outside your project. In the `auto` permission mode Claude Code allows these reads. In the `default` and `acceptEdits` modes it asks for permission in an interactive session and refuses the read in a headless or background session. To allow the reads in every mode, add this rule to `~/.claude/settings.json`:

```json
{
  "permissions": {
    "allow": ["Read(~/.claude/plugins/cache/craft/**)"]
  }
}
```

For an install from a local clone, put the clone's folder in the rule instead, for example `Read(~/code/craft/**)`.

When a subagent replies `NO BRIEF`, this permission is missing.

#### Models behind a gateway

In phase 5, craft proposes a model for the builder and one for the reviewer, from what each model alias (`haiku`, `sonnet`, `opus`, `fable`) points to on your machine. In inline mode it proposes only the reviewer's. You confirm or change the pick together with the choice of mode. craft's dispatch can name only an alias, so a model behind a gateway such as LiteLLM is reachable only through an alias that points to it. Map the alias in `~/.claude/settings.json`:

```json
{
  "env": {
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "<a model name your gateway serves>"
  }
}
```

The variables are `ANTHROPIC_DEFAULT_HAIKU_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL`, `ANTHROPIC_DEFAULT_OPUS_MODEL` and `ANTHROPIC_DEFAULT_FABLE_MODEL`. Two limits apply:

- A main session started with a mapped alias (`--model sonnet`) runs on the mapped model too. Start it with a full model ID, such as `claude-sonnet-5-5`, to keep it.
- An alias of the main session's own model family runs on the session's model, whatever its variable says. Under a Sonnet session, map `haiku`, not `sonnet`. Leave `opus` to a strong model: craft reviews complex tasks on the strongest model it can place, usually `opus`.

To put every subagent on one model:

```json
{
  "env": {
    "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1",
    "CLAUDE_CODE_SUBAGENT_MODEL": "sonnet"
  }
}
```

craft then proposes no models. Anthropic supports Claude Code only on Claude models, so a non-Claude model behind a gateway may stumble on tool calls.

### Google Antigravity

Clone the repository into Antigravity's plugin folder. Antigravity discovers it automatically and enables it. The folder name is the install identifier, so keep it `craft`.

```bash
git clone https://github.com/mahmoud-monem/craft.git ~/.gemini/config/plugins/craft
```

To check, list the plugins with Antigravity's command line. The list shows `craft (enabled)` with 3 skills and 1 rule.

```bash
~/.gemini/bin/agy plugin list
```

Update:

```bash
git -C ~/.gemini/config/plugins/craft pull
```

Remove:

```bash
rm -rf ~/.gemini/config/plugins/craft
```

### Working on the plugin itself

Add the marketplace from a local clone. Claude Code then loads the plugin from that folder, so an edit applies on the next session or after `/reload-plugins`.

```bash
git clone https://github.com/mahmoud-monem/craft.git
claude plugin marketplace add ./craft
claude plugin install craft@craft
```

To try a checkout in one session without installing it:

```bash
claude --plugin-dir ./craft
```

Check a change before you commit it. The checks need [uv](https://docs.astral.sh/uv/).

```bash
uv run pytest                 # tests of the checker
uv run python -m checker .    # structural checks of the plugin's files
claude plugin validate .      # Claude Code's own manifest check
```

## Repository layout

```
.claude-plugin/         Claude Code manifest and marketplace file
.antigravity-plugin/    Antigravity manifest
rules/AGENTS.md         always-on text: router and concise rules (Antigravity loads it)
claude/                 files only Claude Code reads: output style, agent files
skills/
  build/                workflow, phase files, role briefs, principle references
  debug/                debugging process and technique catalog
  scout/                investigator dispatch rules and brief
checker/, tests/        structural check of the plugin, and its tests
pyproject.toml, uv.lock Python project of the checker
.github/workflows/      CI: runs the tests and the checker
docs/dev/               specs and plans for this repository
LICENSE                 MIT license
```

## Design documents

The spec and the plan of this plugin are in `docs/dev/2026-12-18-craft-plugin/`.

## License

MIT. See [LICENSE](LICENSE).
