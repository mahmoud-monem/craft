# Changelog

What changed for people who use craft. The newest version comes first. [CONTRIBUTING.md](CONTRIBUTING.md#versions-and-changelog) says when a number goes up.

Versions before 1.5.0 had no number when they were merged. Their numbers were given afterwards, in the order of the pull requests.

## 2.0.0 - 2026-12-29

- **Opt-in loading.** craft no longer installs a forced output style or always-on rules. Your agent chooses `craft:build` for substantial features and refactors, `craft:debug` for non-trivial bugs, `craft:scout` for broad searches, and `craft:finish-development-branch` to review and finish a branch, while handling small edits directly.
- **One unified build flow.** Tier selection (`trivial`, `small`, `full`), the 300-line and 450-line task caps, and the standing-answer feature are removed. Every build run brainstorms, writes a spec, writes a complete plan scoped by responsibility, runs a stricter plan review for first-pass quality, executes, and hands off to finish.
- **Single-reviewer `finish-development-branch` skill.** Whole-branch verification, review, and pull-request creation now live in a standalone skill with one comprehensive reviewer (adversarial bug hunting, self-verification, spec traceability, whole-branch coherence, and project conventions), replacing the two-reviewer setup and folding recorded minor findings into the single post-review fix round.
- **Automatic model and effort selection.** Subagent models and reasoning effort are chosen automatically by role and complexity without a Phase 5 prompt, and agent files no longer hardcode `model` or `effort` so branch review inherits your session model.

## 1.7.0 - 2026-12-28

- **Native mode.** Your session can build a long plan itself, with a fresh review of each part and of the whole branch. It replaces the mode that built up to three tasks in your session, and craft recommends it or the subagent mode from your plan.
- **Parts and task sizes.** A plan groups its tasks into parts of at most eight. A task estimated above 300 lines is split, or named with its reason before you approve the plan.
- **An end to fixing.** The review of the whole branch gets one fix round and one re-review. When a blocker or a major finding is still there, craft stops and asks, also with the standing answer on.
- **Run numbers.** The report names the mode, counts a native run by its parts, and shows the added lines in all. ([#10](https://github.com/mahmoud-monem/craft/pull/10))

## 1.6.0 - 2026-12-28

- **Tests that prove something.** A builder sees each new test fail at its assertion, not at a missing module. When a test passes at once, the builder breaks the code for a moment to see it fail.
- **Fewer useless tests.** craft writes no test for code that only forwards a call, for the framework, for a constant's value or for wording that no spec fixes. Test doubles hold all fields of the real data. ([#9](https://github.com/mahmoud-monem/craft/pull/9))

## 1.5.0 - 2026-12-25

- **Plan review.** A fresh reviewer compares the plan with the code before you approve it: always in the full tier, and in the small tier when a task is complex. ([#7](https://github.com/mahmoud-monem/craft/pull/7))
- The plugin has a version number. On Claude Code an installed craft updates when this number goes up, and no longer with every commit.

## 1.4.0 - 2026-12-25

- **Smaller, better informed tasks.** A plan holds measured facts, a size for each task, the cases where features meet, and every place that writes the data.
- **Checks against real services** are listed in the plan. A pull request stays a draft while one of them is open.
- **Standing answer.** You can let craft take the option it recommends on small decisions. It writes each one into the plan, and still asks before a push or a pull request.
- **Run report.** A script prints the hours, the cost and the task sizes of a run, and keeps one line for each run on your machine. ([#6](https://github.com/mahmoud-monem/craft/pull/6))

## 1.3.0 - 2026-12-22

- **Changes over several repositories.** One repository holds the plan, each one gets its own branch and pull request, and the review compares both sides of an interface. ([#5](https://github.com/mahmoud-monem/craft/pull/5))

## 1.2.0 - 2026-12-22

- **Cheaper execution.** After a full plan, craft recommends a new session. Each fix round starts a new builder, and an approved task gets none.
- **Stricter reviews.** Builders and reviewers work at high effort and say which references they read. ([#4](https://github.com/mahmoud-monem/craft/pull/4))

## 1.1.0 - 2026-12-21

- **Choice of models.** Before the first task, craft proposes a model for the builder and one for the reviewer, from the models your machine offers. ([#3](https://github.com/mahmoud-monem/craft/pull/3))

## 1.0.0 - 2026-12-19

- First version, for Claude Code and Google Antigravity: the `build` workflow with its three tiers and gates, `debug`, `scout`, and the reference files. ([#1](https://github.com/mahmoud-monem/craft/pull/1), [#2](https://github.com/mahmoud-monem/craft/pull/2))
