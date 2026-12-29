# Contributing to craft

craft is mostly text that a model follows, so a small change of wording can change what a run does. This guide says how to try a change, how to check it and how to bring it in. How the parts fit together is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

This repository is public. Never commit the name of a private product, a path inside a home folder, a key, or text from somebody's transcripts.

## Set up

You need [Claude Code](https://code.claude.com/docs/en/overview) and [uv](https://docs.astral.sh/uv/). Add the marketplace from a local clone:

```bash
git clone https://github.com/mahmoud-monem/craft.git
claude plugin marketplace add ./craft
claude plugin install craft@craft
```

Claude Code then loads the plugin from that folder, whatever its version says. An edit applies in the next session or after `/reload-plugins`.

To try a checkout in one session without installing it:

```bash
claude --plugin-dir ./craft
```

## Make a change

1. Start a branch from `main`, named `<type>/<slug>`, such as `feat/plan-review`. The types are those of [Conventional Commits](https://www.conventionalcommits.org/).
2. For anything larger than a small fix, use craft itself. Its spec and plan go into `docs/dev/<date>-<slug>/`.
3. For a rule that a model follows, run the case without your change first. Keep the rule only when that run shows the problem. See [Try a rule](#try-a-rule).
4. For Python code, write the failing test first.
5. Raise the version when the plugin changes. See [Versions and changelog](#versions-and-changelog).
6. Commit, run the checks, and open a pull request.

## Run the checks

```bash
uv run pytest                                        # tests of the checker and the run report
uv run python -m checker .                           # structure of the plugin's files
uv run python -m checker.version_raise origin/main   # the version went up, if it has to
uvx ruff check checker tests skills/build/scripts    # lint
uvx complexipy checker tests skills/build/scripts --max-complexity-allowed 15  # cognitive complexity
claude plugin validate .                             # Claude Code's own check of the manifest
```

The third one compares commits, so it does not see a change that is not committed yet.

CI runs the first three. `claude plugin validate .` gives warnings about a missing icon and about `CLAUDE.md`, which is meant for this repository and not for users.

## Try a rule

The checks look at the form of the text, not at what a model does with it. Try a changed rule in a scratch repository, never in a real project:

```bash
cd <scratch repository>
claude -p --plugin-dir <your checkout> --model sonnet "<a request that needs the rule>"
```

Run it on the old text and on the new one, and write both results into the commit message. When the old text already gives the right result, say so.

## Versions and changelog

The version is in `.claude-plugin/plugin.json` and nowhere else. On Claude Code an installed craft updates only when it goes up, so a change that is merged under the old number reaches nobody there. On Antigravity an update is a `git pull`, which brings every change.

A pull request that changes a file in `skills/`, `claude/`, `.claude-plugin/`, or `.antigravity-plugin/` raises the version:

| Part | Raise it when |
|---|---|
| major | A plan approved with the version before cannot be continued, or a skill is renamed or removed |
| minor | New behavior |
| patch | A fix, or clearer wording for the same behavior |

Add an entry at the top of [CHANGELOG.md](CHANGELOG.md) in the same pull request:

```markdown
## 1.6.0 - 2026-12-31

- **What a user notices.** One or two sentences. ([#8](https://github.com/mahmoud-monem/craft/pull/8))
```

Write for people who use craft, not about files. A change of the README, the documents, the tests or the checker needs no version and no entry.

## Commits and pull requests

- Commit messages and the title of the pull request follow Conventional Commits, such as `feat(build): have the plan reviewed before it is approved`.
- The description follows the [template](.github/pull_request_template.md). Say what you did not show, too.
- One pull request holds one change.

`main` accepts a change only through a pull request, as one squashed commit. The check `check` has to pass on a branch that is up to date with `main`. Nobody can push to `main` directly, the owner included.
