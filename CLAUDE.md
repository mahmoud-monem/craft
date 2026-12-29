# craft

An opt-in gated development workflow plugin for Claude Code and Google Antigravity. The product is the text in `skills/` and `claude/`. The Python code checks that text and reports on runs.

Read before you change something:

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the parts, who loads them, and why they are built this way.
- [CONTRIBUTING.md](CONTRIBUTING.md): how to try a change, versions, commits, and pull requests.

## Commands

```bash
uv run pytest -q
uv run python -m checker .
uv run python -m checker.version_raise origin/main
uvx ruff check checker tests skills/build/scripts
uvx complexipy checker tests skills/build/scripts --max-complexity-allowed 15
uv run python -m checker.set_version   # writes files, in a pull request that changes the plugin
```

## Rules that are easy to break

Each line is a reminder. The linked section holds the rule.

- This repository is public, and some things never go into it: [the start of CONTRIBUTING.md](CONTRIBUTING.md#contributing-to-craft).
- A pull request that changes the plugin raises the last number of its version by one, with `checker.set_version`, and writes the changelog entry. Set another version only when the user asks for that number: [Versions and changelog](CONTRIBUTING.md#versions-and-changelog).
- Try a changed rule before and after in a scratch repository, because tests cannot show what a model does with it: [Try a rule](CONTRIBUTING.md#try-a-rule).
- Each skill reads only its own folder, maps actions inline without hardcoding agent `model` or `effort`, and stays opt-in: [Parts](docs/ARCHITECTURE.md#parts).
- The run report uses the standard library only ([Run report](docs/ARCHITECTURE.md#run-report)). It sends nothing over the network and stores no path or conversation text ([Run numbers](README.md#run-numbers)).
- Files have line budgets in `checker/config.py`. Shorten the text before raising a budget.
