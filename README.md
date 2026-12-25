# craft

A personal development workflow plugin for Claude Code and Google Antigravity.

It takes a coding task through a gated flow: brainstorm, design, spec, plan, test-driven execution, review, pull request. To keep token use low, a session loads a phase file or a reference only when a step needs it.

## What it does

```
business brainstorm → design brainstorm → design report [gate]
  → spec [gate] → plan + code-level decisions → plan review [gate]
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

### Plan review

Before you are asked to approve a plan, a fresh reviewer compares it with the code: paths that write the data and are missing, statements about existing behavior that are wrong, combinations of cases that are left open, and tasks that a builder could not follow. craft checks each finding, corrects the plan and tells you what changed and what it left out. When a finding would change the spec or an option you chose, it asks you first. The review runs once per plan. In the small tier it runs only when a task is marked `complex`.

In one trial, the review of a plan with 23 tasks took 7 minutes and $4 at list prices. It found 8 of the 67 blocker and major problems that the run had met later. It adds to the review of each task and does not replace it.

### Standing answer

With the question about the execution mode, craft offers the standing answer. With it on, craft takes the option it recommends and goes on. Each decision is one commit with an entry in the plan, and the final report lists them all. A spec or a plan changed this way does not pass its gate again. A task that fails two fix rounds gets one simpler design and two more rounds; without the standing answer, craft stops and asks. A session that resumes the plan offers it again.

With it on, craft still asks before it:

- adds, drops or changes a goal or a non-goal, or weakens an acceptance criterion;
- changes how money moves, or who may do or see what;
- touches live data, or does something that cannot be undone;
- pushes, or opens a pull request.

When it is not clear on which side a decision falls, craft asks.

### Real-service checks

Behavior that the tests cover only with a fake service, a fake model or no real rendering gets a check in the plan: what to do, what must come out, what it needs and who runs it. Craft names each missing key before execution starts, without printing a value. While a check is open, the pull request opens as a draft that lists the open checks first, and you can waive a check. Where the repository has no draft pull requests, the title starts with `WIP`. Your approval of the draft also covers marking it ready once the last open check passes, also in a later session. A failed check is fixed, and craft asks before it pushes the fix; the pull request stays a draft until the fix is pushed. A check that passed is open again when a later commit changes what it tried, and the finish phase treats it like any other open check.

### Several repositories

A change can span several git repositories, such as a backend and its frontend. The repository where you start is the home: it holds the spec, the plan and the ticks. Every repository gets a branch with the same name, its own branch review and its own pull request. The pull requests link each other and state the merge order. Each branch reviewer also compares the contracts between the repositories.

You can resume from any of the checkouts. The branch in every other repository remembers the home in its git config (`branch.<name>.craft-home`), on this machine only.

Claude Code asks before it works outside the folder it started in. To allow the other checkouts, run `/add-dir <checkout>`, or start with `claude --add-dir <checkout>`.

## Run numbers

The final report of a run shows what the run took. To get the numbers yourself, run this in the root of a clone of this repository. With an installed plugin, put the plugin's folder in front of `skills/`.

```bash
python3 skills/build/scripts/run_report <plan file>
```

`<plan file>` is the plan, or the combined file, in the checkout or worktree where the run happened. The script needs Python 3.11 or later and no package. It reads the transcripts of Claude Code, so it has no numbers for a run in Antigravity.

A run lasts from its first subagent to the end of its last one in each session, so the planning phases are not counted. The plan review is left out too. The numbers are:

- hours: in all, agents at work, asleep, waiting for you, and the rest. Time asleep comes from the sleep log of macOS; without that log, or when it no longer reaches back to the start of the run, it is unknown, and the other times may include sleep;
- cost at list prices, with the date they were read: main session, builds, fix rounds, reviews, re-reviews, branch review and other subagents;
- tasks: how many, how many passed their first review, and how many fix rounds they took;
- size: the median of the added lines per task, and the tasks above 300. Lock files, snapshots, generated files, fixtures, and JSON, CSV and SVG files do not count.

A number that cannot be determined shows as unknown, never as zero. For a model without a list price, the report shows its tokens and says that its cost is missing, and the total covers only the priced requests.

Each report writes one line to `craft/runs.jsonl` in your Claude configuration folder (`CLAUDE_CONFIG_DIR`, otherwise `~/.claude`), and replaces the line of the same run. The line holds the repository's name, the plan's name, dates and numbers: no code, no conversation text and no path. A later measurement of a run that has not grown can know less: the sleep log goes back only some days, and a size needs the checkout of its task. The line then keeps the earlier hours when the time asleep is no longer known, and the earlier sizes when more tasks miss one; the report shows only what is known now. Add `--no-history` to leave the file as it is. The script sends nothing over the network.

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

In phase 5, craft proposes a model for the builder and one for the reviewer, from what each model alias (`haiku`, `sonnet`, `opus`, `fable`) points to on your machine. In inline mode it proposes only the reviewer's. You confirm or change the pick together with the choice of mode. The plan review of phase 4 runs on `opus` without a question, unless a variable maps `opus` to another model or forces one model on every subagent. craft's dispatch can name only an alias, so a model behind a gateway such as LiteLLM is reachable only through an alias that points to it. Map the alias in `~/.claude/settings.json`:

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
  build/                workflow, phase files, role briefs, principle references,
                        and the run report script (scripts/run_report/)
  debug/                debugging process and technique catalog
  scout/                investigator dispatch rules and brief
checker/, tests/        structural check of the plugin; tests of it and of the run report
pyproject.toml, uv.lock Python project of the checker
.github/workflows/      CI: runs the tests and the checker
docs/dev/               specs and plans for this repository
LICENSE                 MIT license
```

## Design documents

The spec and the plan of this plugin are in `docs/dev/2026-12-18-craft-plugin/`.

## License

MIT. See [LICENSE](LICENSE).
