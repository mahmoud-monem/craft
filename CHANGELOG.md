# Changelog

What changed for people who use craft. The newest version comes first. [CONTRIBUTING.md](CONTRIBUTING.md#versions-and-changelog) says how a version gets its number.

The versions 0.0.0 to 0.7.0 were published as 1.0.0 to 1.7.0. Those before 0.5.0 had no number when they were merged and got one afterwards, in the order of the pull requests.

## 0.7.1 - 2026-12-29

- **Opt-in loading.** craft no longer installs a forced output style or always-on rules. The agent loads `craft:build`, `craft:debug`, `craft:scout`, or `craft:finish-development-branch` only when needed, and handles small edits directly.
- **One unified build flow.** This release removes tier selection, the 300-line and 450-line task caps, and the standing-answer feature. Every build run brainstorms, writes a spec and complete plan, runs a stricter plan review, executes, and hands off to finish.
- **Single-reviewer `finish-development-branch` skill.** A new standalone skill owns whole-branch verification, review, and pull-request creation. One comprehensive reviewer replaces the two-reviewer setup, and recorded minor findings fold into the single post-review fix round.
- **Automatic model and effort selection.** Skills choose subagent models and reasoning effort automatically without a Phase 5 prompt. Agent files no longer pin `model` or `effort`, so branch review can inherit your session model.

## 0.7.0 - 2026-12-28

Version set by hand.

- **The numbers restart below 1.0.0.** What was 1.7.0 is now 0.7.0, and each change of craft raises the last number by one. `claude plugin update` installs 0.7.0 over a 1.x version. ([#11](https://github.com/mahmoud-monem/craft/pull/11))
- **Native mode.** Your session can build a long plan itself, with a fresh review of each part and of the whole branch. It replaces the mode that built up to three tasks in your session, and craft recommends it or the subagent mode from your plan.
- **Parts and task sizes.** A plan groups its tasks into parts of at most eight. A task estimated above 300 lines is split, or named with its reason before you approve the plan.
- **An end to fixing.** The review of the whole branch gets one fix round and one re-review. When a blocker or a major finding is still there, craft stops and asks, also with the standing answer on.
- **Run numbers.** The report names the mode, counts a native run by its parts, and shows the added lines in all. ([#10](https://github.com/mahmoud-monem/craft/pull/10))

## 0.6.0 - 2026-12-28

- **Tests that prove something.** A builder sees each new test fail at its assertion, not at a missing module. When a test passes at once, the builder breaks the code for a moment to see it fail.
- **Fewer useless tests.** craft writes no test for code that only forwards a call, for the framework, for a constant's value or for wording that no spec fixes. Test doubles hold all fields of the real data. ([#9](https://github.com/mahmoud-monem/craft/pull/9))

## 0.5.0 - 2026-12-25

- **Plan review.** A fresh reviewer compares the plan with the code before you approve it: always in the full tier, and in the small tier when a task is complex. ([#7](https://github.com/mahmoud-monem/craft/pull/7))
- The plugin has a version number. On Claude Code an installed craft updates when this number changes, and no longer with every commit.

## 0.4.0 - 2026-12-25

- **Smaller, better informed tasks.** A plan holds measured facts, a size for each task, the cases where features meet, and every place that writes the data.
- **Checks against real services** are listed in the plan. A pull request stays a draft while one of them is open.
- **Standing answer.** You can let craft take the option it recommends on small decisions. It writes each one into the plan, and still asks before a push or a pull request.
- **Run report.** A script prints the hours, the cost and the task sizes of a run, and keeps one line for each run on your machine. ([#6](https://github.com/mahmoud-monem/craft/pull/6))

## 0.3.0 - 2026-12-22

- **Changes over several repositories.** One repository holds the plan, each one gets its own branch and pull request, and the review compares both sides of an interface. ([#5](https://github.com/mahmoud-monem/craft/pull/5))

## 0.2.0 - 2026-12-22

- **Cheaper execution.** After a full plan, craft recommends a new session. Each fix round starts a new builder, and an approved task gets none.
- **Stricter reviews.** Builders and reviewers work at high effort and say which references they read. ([#4](https://github.com/mahmoud-monem/craft/pull/4))

## 0.1.0 - 2026-12-21

- **Choice of models.** Before the first task, craft proposes a model for the builder and one for the reviewer, from the models your machine offers. ([#3](https://github.com/mahmoud-monem/craft/pull/3))

## 0.0.0 - 2026-12-19

- First version, for Claude Code and Google Antigravity: the `build` workflow with its three tiers and gates, `debug`, `scout`, and the reference files. ([#1](https://github.com/mahmoud-monem/craft/pull/1), [#2](https://github.com/mahmoud-monem/craft/pull/2))
