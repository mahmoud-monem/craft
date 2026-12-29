# Architecture of craft

How the plugin is built, and why. What it does for a user is in the [README](../README.md). How to change it is in [CONTRIBUTING.md](../CONTRIBUTING.md). The specs in [dev/](dev/) hold the full reasoning of each change; they describe the day they were written, and this document describes today.

## The idea

craft is text that a model reads while it works. No server and no hook runs. Three things follow from that:

- **Text costs tokens on every turn**, so a session loads as little as it can, as late as it can.
- **A model forgets, and sessions end**, so the state of a run is in files and commits, never only in the conversation.
- **A model that wrote something judges it badly**, so a fresh subagent reviews it.

## Parts

```
                     Claude Code                     Antigravity
                          |                               |
manifest         .claude-plugin/                .antigravity-plugin/
always-on text   claude/output-styles/craft.md  rules/AGENTS.md       (same text)
agent files      claude/agents/*.md             built-in subagents
                          |                               |
                          +---------------+---------------+
                                          |
skills                skills/build    skills/debug    skills/scout
                          |
                          +-- phases/       one file per phase, small tier, extra rules
                          +-- briefs/       what a builder, reviewer or plan reviewer does
                          +-- references/   principles, stacks and agent SDKs
                          +-- scripts/      run report
```

| Part | Loaded when |
|---|---|
| Always-on text: routes a request to a skill, sets the terse style, maps actions to tools | Every session |
| `SKILL.md` of a skill | The skill starts |
| A phase file | The run enters that phase |
| A brief | A subagent starts, in its own context. In native mode the session reads the builder's brief itself |
| A reference | A task or a decision names it |

Rules of this layout:

- **A skill stands alone.** Every file it reads is in its own folder and linked relatively, so no path depends on the machine or the harness.
- **One source for two harnesses.** Skills name actions ("dispatch a subagent"), and the always-on text says which tool that is. The agent files hold only settings, such as the tools, the model and a turn limit, and send the subagent to the brief that its dispatch names.
- **One text exists twice:** the always-on text, because each harness loads it from another place. The checker fails when the two differ.

## How a run goes

The `build` skill first looks for work to resume, and otherwise proposes a tier.

| Tier | Way through |
|---|---|
| trivial | Test, code, checks. No branch and no plan |
| small | Design report, one file with spec and plan, execution, finish. The plan is reviewed only when a task is complex |
| full | Discovery, design report, spec, plan with its review, execution, finish |

```
design report --> spec --> plan --> plan review --> choice of mode --> execution --> finish
      gate        gate              (fresh)  gate        gate                        asks before a push
                                                                                     and a pull request

subagents, per task:  builder builds, test first --> fresh review --> tick in the plan
                                  ^                       |
                                  +------ fix round ------+

native, per part:     session builds and ticks each task --> fresh review --> approved in the plan
                                  ^                               |
                                  +---------- fix round ----------+

A task or a part gets at most two fix rounds, then a person or a redesign.
```

- **Gates** pass only on the user's explicit approval. craft never merges.
- **Execution** takes one task at a time, in plan order. In subagent mode a builder writes the code and a reviewer checks each task. In native mode the session writes it, by the builder's brief, and a reviewer checks each part: at most eight tasks in a row, after which something works. A plan with one part has no part review; the branch review is its review. `phases/native.md` holds the rules of this mode, and only a native run reads it. In both modes the reviewer is a fresh subagent.
- **Finish** runs every check, reviews the whole branch, and opens the pull request after the user agrees. The findings worth fixing get one fix round, with one re-review when a blocker or a major finding was among them; when one is still there, the user decides. While a check against a real service is open, the pull request is a draft.
- **The other skills:** `debug` finds and proves a root cause and then hands the fix to `build`. `scout` sends read-only investigators, on a model picked by the difficulty of the question.

## Subagents

A dispatch is a fixed block. In `build` it holds paths: brief, checkout, spec, plan, task, references. A fix round adds the findings to fix. In `scout` it holds the path of the brief, the goal, what is known, where to look and the questions. No block holds the content of a file, so the main session does not pay for text that only the subagent needs. A subagent that cannot read its brief answers `NO BRIEF` and stops.

| Role | Changes files | Gets | Returns |
|---|---|---|---|
| scout | no | A question and what is known | Facts with file and line |
| builder | yes | One task, or the findings to fix | A status and a commit |
| reviewer | no | A diff of a task, a part or the branch, the plan and the references | Findings and a verdict |
| plan reviewer | no | The spec, the plan and the code | Findings and a verdict |

A builder is never resumed, because its whole context would be paid for again. A fix round starts a new one.

## Where state lives

| State | Place |
|---|---|
| Spec and plan, with their status | `docs/dev/<date>-<slug>/`, committed on the branch |
| Progress | The ticks in the plan, one commit each |
| Parts and their reviews | The table `## Parts` of the plan, one commit for each change of a `Review` cell |
| Start of a native session, and a change back to subagents | Lines `Mode: native since <time>` and `Mode: subagents since <time>` in the plan |
| Decisions taken without the user | The section "Decisions taken" of the plan |
| Minor findings that wait | The messages of the commits of the plan: ticks and part approvals |
| Where the plan of a second repository is | `branch.<name>.craft-home` in its git configuration |
| Numbers of past runs | `craft/runs.jsonl` in the Claude configuration folder |

So a new session can go on from any point. It finds the plan by the status in its header, whatever the file is called.

## Run report

`skills/build/scripts/run_report/` says what a run cost. It is part of the plugin, so it uses only the standard library of Python 3.11.

```
plan_file.py                                                  native starts, ticked tasks
transcripts.py --> run.py --> run_numbers.py --> summary.py   what the user sees
  records.py       (Run)         ^    ^      \-> history.py   one line per run
  dispatch.py                    |    |
                       sleep_log.py  git_checkout.py          time asleep, added lines, tick times
                                      prices.py               list prices
```

`cli.py` connects them. `plan_file.py`, `transcripts.py`, `sleep_log.py` and `git_checkout.py` read from the outside. `run_numbers.py` only calculates, from what `cli.py` gives it. `timeline.py` holds the arithmetic on spans of time that the others share. A number that cannot be determined is unknown, never zero.

## Checker

`checker/` keeps the text in shape, and CI runs it. It is not needed to use the plugin.

- Each check is a class with `run(repo) -> list[Violation]`. `checker/config.py` lists the checks with their settings, `runner.py` runs them, and `Repo` is the only access to files.
- It checks what a script can decide: links, line budgets, frontmatter, rule numbers, the paths in the manifest, the two copies of the always-on text, paths of a home folder, and that the version has its entry in the changelog.
- `checker/version_raise.py` is a command of its own, because it compares with the base branch. The other checks need only the files.
- `checker/set_version.py` is the only part that writes: it raises or sets the version in the manifest and adds the entry to the changelog, or renumbers the entry that is not on `origin/main` yet.
- Both commands read git through `checker/git_checkout.py`.
- It cannot say what a model does with a rule. Trials in scratch repositories show that.

## Decisions and their reasons

| Decision | Reason |
|---|---|
| A forced output style brings the always-on text to Claude Code, not a hook | The same result without a script that runs in every session |
| One file per phase | A session reads only the phase it is in |
| Plans describe the design, with code only for the tricky parts | Code would otherwise be written twice |
| One fresh reviewer per task or part, and one for the whole branch | It costs less than one reviewer per principle, and in a trial it found the defects that were planted |
| A new session after a full plan | The planning session is large, and each turn pays for all of it again |
| The plan is reviewed before its approval | About half of the serious findings in measured runs came from gaps in the plan |
| The rules and conventions of the project win over the references | The plugin serves projects that already have their own |
| A version number that every change of the plugin raises | People can say what they run, and on Claude Code a merged change reaches them without a separate release |
| Each raise is one step of the last number, and any other version is set by hand | Nobody has to judge how large a change is, and a jump is a decision of the owner that the changelog shows |
