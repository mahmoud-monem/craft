# craft

A personal development workflow plugin for Claude Code and Google Antigravity.

It takes a coding task through a gated flow — brainstorm, design, spec, plan, test-driven execution, review, pull request — and is built to spend as few tokens as it can.

> **Status: skeleton stage.** The manifests, the always-on rule and three skill stubs exist on the `feat/craft-v1` branch. The workflow itself is not written yet, so do not install the plugin yet. The install steps below are the intended procedure and will be verified before the first build lands on `main`.

## What it does

```
business brainstorm → design brainstorm → design report [gate]
  → spec [gate] → plan + code-level decisions [gate]
  → execute (TDD, one fresh reviewer per task)
  → whole-branch review → pull request
```

Every gate waits for an explicit approval. The workflow proposes a tier for each task, and you confirm or override it.

| Tier | When | Flow |
|---|---|---|
| trivial | At most 2 files, no design decision | TDD when behavior changes, then a self-check |
| small | One component, at most 3 tasks | One brainstorm round, design report, one combined spec-and-plan file, execution, review, pull request |
| full | Anything larger or ambiguous | Every phase above |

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

Remove:

```bash
claude plugin uninstall craft@craft
claude plugin marketplace remove craft
```

While the plugin is enabled, its output style replaces the one you selected. That is how the always-on rule is delivered.

### Google Antigravity

Clone the repository into Antigravity's plugin folder. Antigravity discovers it automatically and enables it. The folder name is the install identifier, so keep it `craft`.

```bash
git clone https://github.com/mahmoud-monem/craft.git ~/.gemini/config/plugins/craft
```

On Windows the folder is `%USERPROFILE%\.gemini\config\plugins\craft`.

Update:

```bash
git -C ~/.gemini/config/plugins/craft pull
```

Disable or uninstall it from its page under Customizations.

### Working on the plugin itself

Add the marketplace from a local clone. Claude Code then loads the plugin in place, so an edit applies on the next session or after `/reload-plugins`.

```bash
git clone https://github.com/mahmoud-monem/craft.git
claude plugin marketplace add ./craft
claude plugin install craft@craft
```

## Repository layout

```
.claude-plugin/         Claude Code manifest and marketplace file
.antigravity-plugin/    Antigravity manifest
rules/AGENTS.md         always-on text: router and concise rules (Antigravity loads it)
claude/                 files only Claude Code reads: output style, agent wrappers
skills/
  build/                workflow, phase files, role briefs, principle references
  debug/                debugging process and technique catalog
  scout/                investigator dispatch rules and brief
scripts/check.sh        structural check: size budgets, links, portability
docs/dev/               specs and plans for this repository
```

## Design documents

The approved spec is `docs/dev/2026-12-18-craft-plugin/spec.md`. It lives on the `feat/craft-v1` branch until that branch merges.
