# Architecture of craft

This document explains how craft is built and why. See [README.md](../README.md) for usage and [CONTRIBUTING.md](../CONTRIBUTING.md) for contribution rules. Specs in [dev/](dev/) record the reasoning at the time each change was written.

## The idea

craft is text that a model reads while working. No server and no hook run. Three principles follow:

- **Text costs tokens on every turn**, so craft loads nothing until a skill starts, and loads phase files and references lazily.
- **Models forget and sessions end**, so run state lives in committed files on the branch, never only in chat.
- **A model that wrote code judges it badly**, so a fresh subagent reviews plans, tasks, parts, and whole branches.

## Parts

```
                     Claude Code                     Antigravity
                          |                               |
manifest         .claude-plugin/                .antigravity-plugin/
agent files      claude/agents/*.md             built-in subagents
                          |                               |
                          +---------------+---------------+
                                          |
skills           skills/build   skills/debug   skills/scout   skills/finish-development-branch
                   |                                             |
                   +-- phases/       phase files, native, multi-repo
                   +-- briefs/       builder, task/part reviewer, plan reviewer
                   +-- references/   principles, stacks, agent SDKs
                   +-- scripts/      run_report
                                                                 +-- briefs/  branch-reviewer
```

| Part | Loaded when |
|---|---|
| Skill `description` in frontmatter | Session start (used by the host agent to decide whether to load craft) |
| `SKILL.md` of a skill | The user or host agent invokes that skill |
| A phase file | `craft:build` enters that phase |
| A brief | A subagent starts in its own context (in native mode, the session reads `builder.md` itself) |
| A reference | A phase or task names it |

Layout rules:

- **Each skill stands alone.** Every relative link stays inside that skill's folder, so no path depends on the machine or harness. `craft:build` Phase 6 invokes `craft:finish-development-branch` by skill name and passes absolute paths.
- **One source for two harnesses.** Skills name actions and map them inline to Claude Code and Antigravity tools. Agent files in `claude/agents/*.md` hold only tool permissions and turn settings; they omit `model` and `effort` so skills control both dynamically and session model inheritance works.

## How a run goes

`craft:build` checks for in-flight work on the branch to resume; otherwise it starts at Phase 1 (Discovery). There is no tier selection.

```
discovery -> design [gate] -> spec [gate] -> plan + plan review [gate]
  -> choice of mode [gate] -> execute -> finish-development-branch [asks before push/PR]

subagents, per task:  builder (test first) -> fresh task review -> tick in plan
                           ^                         |
                           +------- fix round -------+

native, per part:     session builds & ticks -> fresh part review -> cell in plan
                           ^                          |
                           +-------- fix round -------+

A task or part gets at most two fix rounds; then craft stops and asks the user.
```

- **Gates** pass only on explicit user approval. craft never merges.
- **Plan review** runs once on every plan before approval, at `opus` / `high`, checking spec coverage, writers, callers, contracts, error and boundary paths, concurrency, and auth/config wiring.
- **Execution** builds one task at a time in plan order. Subagent mode dispatches a fresh builder and reviewer per task. Native mode builds in the session and reviews each part (at most eight consecutive tasks of one repository). A one-part plan skips part review and uses the whole-branch review.
- **Finish (`craft:finish-development-branch`)** runs these steps in order:
  1. Run the full test suite, lint, and type check.
  2. Dispatch one comprehensive branch reviewer at `effort: xhigh`, inheriting the session model (or using `opus` when the session runs on Haiku or Sonnet).
  3. Fix worthy branch findings together with recorded minor findings in one fix round.
  4. Run at most one re-review if a blocker or major finding was fixed.
  5. Run open real-service checks when a plan exists.
  6. Print `run_report` when a plan exists.
  7. Ask before pushing and opening the pull request.
- **Other skills:** `craft:debug` proves a root cause before fixing (applying localized fixes directly and handing off multi-component redesigns to `craft:build`). `craft:scout` dispatches read-only investigators at automatic `(model, effort)` tiers.

## Subagents

Dispatches use fixed blocks with absolute paths, never pasted file content. `FINDINGS:` is always the last field so `run_report` parses header fields cleanly. Outside git, `FILES:` replaces `DIFF:`. A subagent that cannot read its brief replies `NO BRIEF` and stops. An empty or truncated reply missing `STATUS:` or `VERDICT:` retries once before stopping.

| Role | Changes files | Automatic model / effort | Returns |
|---|---|---|---|
| scout | no | `haiku`/`low`, `sonnet`/`medium`, or `opus`/`high` | `path:line` facts and conclusion |
| builder | yes | `sonnet`/`medium` (normal), `sonnet`/`high` (`complex`) | `STATUS` and commit |
| task/part reviewer | no | `sonnet`/`medium` (normal), `opus`/`high` (`complex`) | findings, `REFS READ`, `VERDICT` |
| plan reviewer | no | `opus`/`high` | findings and `VERDICT` |
| branch reviewer | no | inherit session model (or `opus` if Haiku/Sonnet) / `xhigh` | verified findings and `VERDICT` |

A builder is never resumed; each fix round starts a fresh builder.

## Where state lives

| State | Location |
|---|---|
| Spec and plan with status | `docs/dev/<date>-<slug>/`, committed on the branch |
| Task progress | Ticks in `plan.md`, one commit each |
| Parts and part reviews | `## Parts` table in `plan.md`, one commit per `Review` change |
| Native mode transitions | `Mode: native since <time>` and `Mode: subagents since <time>` in `plan.md` |
| Minor findings waiting for finish | Commit messages of plan ticks and part approvals |
| Home checkout for a second repository | `branch.<name>.craft-home` in git config |
| Historical run metrics | `craft/runs.jsonl` in the Claude config folder |

## Run report

`skills/build/scripts/run_report/` calculates run metrics using only the Python 3.11+ standard library.

```
plan_file.py                                                  native starts, ticked tasks
transcripts.py --> run.py --> run_numbers.py --> summary.py   formatted report
  records.py       (Run)         ^    ^      \-> history.py   sanitized JSONL history
  dispatch.py                    |    |
                       sleep_log.py  git_checkout.py          sleep time, line counts, tick times
                                      prices.py               list prices
```

`cli.py` wires these modules together. `dispatch.py` classifies any dispatch with `SCOPE: branch` and `PLAN:` as `Role.BRANCH_REVIEW`, so `finish-development-branch` dispatches report cleanly without changes. Unknown numbers display as unknown, never zero.

## Checker

`checker/` validates plugin structure in CI:

- Each check implements `run(repo) -> list[Violation]`. `checker/config.py` configures all checks, `runner.py` executes them, and `Repo` mediates file reads.
- Active checks cover required files, line budgets, skill frontmatter, standalone relative links, portable paths, reference shape, rule IDs, manifest paths, required and forbidden agent frontmatter (`model` and `effort` are forbidden in `claude/agents/*.md`), and changelog release parity.
- `checker/version_raise.py` compares the branch against the base branch to verify the version rose by one step when plugin files changed (or was explicitly set by hand).
- `checker/set_version.py` is the only command that writes: it updates the manifest version and adds or renumbers the top changelog entry.
- Both version commands read git through `checker/git_checkout.py`.
- Static checks cannot predict how a model follows a rule; scratch-repository trials verify rule behavior.

## Decisions and their reasons

| Decision | Reason |
|---|---|
| Opt-in skills with no always-on output style | Avoids overriding the host output style and keeps small edits out of heavy workflow ceremony |
| One file per phase | A session loads only the phase it is in |
| Plans describe the design, with code only for tricky parts | Avoids writing the implementation twice |
| A new session after a plan | The planning session is large, and each turn pays for all of it again |
| One unified build flow without tiers or standing answer | Once small edits stay outside craft, one clear flow removes redundant gates and prompts |
| Mandatory plan review before approval | About half of the serious findings in measured runs came from plan gaps. Checking writers, callers, error paths, and wiring catches them before coding starts |
| Single comprehensive branch reviewer in `finish-development-branch` | Replaces two parallel reviewers (`craft:reviewer` + built-in `code-review`), cuts latency, and combines adversarial bug hunting with spec and rule checks |
| No hardcoded `model` or `effort` in `claude/agents/*.md` | Lets skills pick both per dispatch and lets branch review inherit non-Claude session models cleanly |
| Combined post-review fix round for recorded minors | Eliminates a duplicate pre-review minor-fix builder pass |
| Project rules win over bundled references | Lets craft serve repositories with established conventions |
| Version change on every plugin change | Ensures Claude Code updates installed copies after merge |
| Each raise is one step of the last number, and any other version is set by hand | Removes guesswork about change size and records explicit owner jumps in the changelog |
