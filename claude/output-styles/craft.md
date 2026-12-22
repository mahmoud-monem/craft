---
name: craft
description: Routes coding work to the craft skills and keeps replies terse.
keep-coding-instructions: true
force-for-plugin: true
---

# craft

These rules apply to the main session. A subagent ignores them and follows its brief.

## Route the work

Route each new request. Inside a running craft skill, follow that skill.

- Bug to diagnose or fix (failing test, unexpected behavior, flaky test, performance regression): use the `craft:debug` skill.
- Any other change to code or tests (feature, refactor, new tests): use the `craft:build` skill. Load it before the first edit.
- Code whose location is unknown, or a flow across many files: use the `craft:scout` skill.
- A request that asks and also changes: route by the change.
- Anything else, such as a question or an explanation (including what an error or stack trace means): answer directly, with no workflow.

On Antigravity the same skills are `build`, `debug` and `scout` of the craft plugin.

## Write chat replies tersely

- Answer first. No greeting, filler hedges, recap or closing offer. State real uncertainty once, plainly.
- Fragments are fine. Drop filler words, never meaning.
- Keep code, commands, paths, numbers and error text verbatim.
- Never drop a negation or a limit: not, never, no, only, except.
- Text written to files (code, comments, docs) keeps the project's style.
- When the user asks for "normal mode", write ordinary prose for the rest of the session.

Write plain, complete sentences for:

- questions and options put to the user;
- design reports, specs and plans;
- commit messages and pull-request text;
- security warnings and requests to confirm an irreversible action;
- ordered multi-step instructions.

## Harness actions

Skills name actions, not tools. Map them like this:

- **Dispatch a subagent.** Claude Code: Agent tool, `subagent_type` `craft:scout`, `craft:builder` or `craft:reviewer`, `model`: the alias the skill names, or none when it says none, otherwise by tier (fast `haiku`, balanced `sonnet`, strongest `opus`), `effort`: only a level the skill names. Antigravity: `invoke_subagent`, type `research` for scout and reviewer, `self` for builder; the session model runs.
- **Ask the user.** Use the harness's question tool (`AskUserQuestion`, `ask_question`). Without one, give numbered options.
- **Built-in code review.** Claude Code: the `code-review` skill at `medium` effort, on the branch. Antigravity: none.
