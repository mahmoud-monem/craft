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
```

## Rules that are easy to break

- **This repository is public.** No name of a private product, no path inside a home folder, no text from a transcript.
- **A change of the plugin raises the version** in `.claude-plugin/plugin.json` and adds an entry to `CHANGELOG.md`. Otherwise it does not reach an installed craft on Claude Code.
- **The always-on text exists twice.** Change `rules/AGENTS.md` and `claude/output-styles/craft.md` together. The checker compares them.
- **A skill reads only files in its own folder,** by relative links.
- **Files have line budgets** in `checker/config.py`. Shorten the text before you raise a budget.
- **Skills name actions, not tools** ("ask the user"), because two harnesses read them. The always-on text maps the actions to tools.
- **Try a changed rule** in a scratch repository, before and after the change. The tests cannot show what a model does with it.
- **The run report uses the standard library only.** It sends nothing over the network, and its history holds no path and no text of a conversation.
