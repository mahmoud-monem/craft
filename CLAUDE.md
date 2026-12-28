# craft

A plugin for Claude Code and Google Antigravity: a gated development workflow. The product is the text in `skills/`, `claude/` and `rules/`. The Python code checks that text and reports on runs.

Read before you change something:

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the parts, who loads them, and why they are built this way.
- [CONTRIBUTING.md](CONTRIBUTING.md): how to try a change, versions, commits and pull requests.

## Commands

```bash
uv run pytest -q
uv run python -m checker .
uv run python -m checker.version_raise origin/main
uvx ruff check checker tests skills/build/scripts
uv run python -m checker.set_version   # writes files: once in a pull request that changes the plugin
```

## Rules that are easy to break

Each line is a reminder. The linked section holds the rule.

- This repository is public, and some things never go into it: [the start of CONTRIBUTING.md](CONTRIBUTING.md#contributing-to-craft).
- A pull request that changes the plugin raises the last number of its version by one, with `checker.set_version`, and writes the changelog entry. Set another version only when the user asks for that number: [Versions and changelog](CONTRIBUTING.md#versions-and-changelog).
- A changed rule is tried before and after the change, because the tests cannot show what a model does with it: [Try a rule](CONTRIBUTING.md#try-a-rule).
- A skill reads only its own folder, names actions and not tools, and the always-on text has two copies that change together: [Parts](docs/ARCHITECTURE.md#parts).
- The run report uses the standard library only ([Run report](docs/ARCHITECTURE.md#run-report)). It sends nothing over the network and keeps no path and no conversation text ([Run numbers](README.md#run-numbers)).
- Files have line budgets, in `checker/config.py`. Shorten the text before you raise a budget.
