# Phase 6 — Finish

Hand the finished work to `craft:finish-development-branch` for whole-branch verification, single-reviewer review, and pull-request creation.

## Preconditions

1. When the plan has a `Mode: native` line and any part whose `Review` is `open` or `changes-required`, stop and return to [phase 5](5-execute.md) first, even when the request named `finish`.
2. When any task in the plan is still unticked, stop and return to [phase 5](5-execute.md).

## Handoff

Invoke the `craft:finish-development-branch` skill (`finish-development-branch` on Antigravity) and pass it these absolute paths:

- `SPEC`: absolute path of the spec (or the legacy combined file).
- `PLAN`: absolute path of the plan (containing any `## Parts`, `## Real-service checks`, and `## Repositories` tables).
- `REFS`: `<this skill's folder>/references/core.md` first, then the absolute path of every other reference named in `PLAN`.
- `RUN_REPORT`: `<this skill's folder>/scripts/run_report`.

Follow `craft:finish-development-branch` to completion. Do not run a separate pre-review minor-fix pass and do not invoke any second built-in code review alongside it: `craft:finish-development-branch` folds recorded minor findings into its single post-review fix round and runs one comprehensive branch reviewer.
