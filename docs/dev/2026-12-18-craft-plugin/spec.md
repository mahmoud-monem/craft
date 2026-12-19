# craft — personal development workflow plugin

| | |
|---|---|
| Status | Approved |
| Date | 2026-12-18 |
| Tier | full |
| Harnesses | Claude Code, Google Antigravity |

## 1. Context

The owner works today with the superpowers plugin (workflow), the caveman plugin (terse output) and three guard skills (clean-code-guard, test-guard, docs-guard). Superpowers is generic and token-heavy: it injects a router of about 3 KB into every session, writes implementation code twice (once in the plan, once in the code base) and runs two reviewers per task.

`craft` replaces all of them with one plugin shaped around the owner's own process. Two goals rank above the rest: the workflow fits how the owner works, and it spends as few tokens as possible.

## 2. Goals and non-goals

### Goals

- **G1 Gated flow.** Business brainstorm, design brainstorm, design report, spec, plan, execution, whole-branch review, pull request, with an explicit gate after the design report, the spec and the plan, and a fourth gate before the first task: the choice of execution mode.
- **G2 Principles.** Clean code, clean architecture, OOP and SOLID, justified design patterns, language and framework practice, REST practice for APIs, backend practice, agent practice when building agents, pragmatic engineering without over-engineering. Applied when code is written and checked when it is reviewed.
- **G3 Tests.** TDD during execution. Unit and integration tests that cover every case the task introduces, following the test framework's practice.
- **G4 Debugging.** A systematic-debugging skill.
- **G5 Investigation.** A skill that dispatches investigators with a model chosen per task.
- **G6 Concise mode.** Always-on terse output.
- **G7 Self-contained.** No dependency on any external plugin or skill. Features built into the harness are allowed (for example `/code-review` on Claude Code).
- **G8 Two harnesses, one source.** Claude Code and Antigravity run from the same files.
- **G9 Low token cost.** Measurable budgets, section 8.
- **G10 Portable install.** The plugin installs on another machine from a git clone, on both harnesses, following the README alone. No file holds a machine-specific path.

### Non-goals

- Harnesses other than Claude Code and Antigravity.
- Public distribution or a marketplace listing.
- Replacing linters, formatters, type checkers or test runners.
- Running plan tasks in parallel.
- An automated evaluation suite for prompt quality. Validation is a structural check plus trial runs, section 10.

## 3. Decision log

| # | Decision |
|---|---|
| D1 | Packaged as a personal plugin named `craft`; this repository is also its local marketplace. |
| D2 | Always on. A short rule routes every coding task into the workflow, which proposes a tier. |
| D3 | One orchestrator skill (`craft:build`) with one file per phase, read only when that phase starts. |
| D4 | The plugin owns every principle reference. The guard skills serve only as a model for format. |
| D5 | Plans are design-level, with real code only for parts that are hard to get right. |
| D6 | One fresh reviewer per task. Deep review once, on the whole branch. |
| D7 | Models are tiered per role; the investigator's tier depends on the question. |
| D8 | Each spec gets a new branch. The agent asks whether to use a new worktree or the current checkout. |
| D9 | Spec and plan live in the repository under `docs/dev/<date>-<slug>/` and are committed on the feature branch. |
| D10 | Bundled stack references, one file per language or framework so a project loads only what it uses: TypeScript, NestJS, React, Next.js, Angular, Jest and Vitest, Python with pytest, FastAPI. |
| D11 | Agent references: framework-agnostic principles, plus Google ADK and Vercel AI SDK files loaded only when the project uses that SDK. |
| D12 | Final review on Claude Code combines the built-in `/code-review` with the plugin's own reviewer. |
| D13 | Version 1 supports Claude Code and Antigravity. |
| D14 | On Claude Code the always-on text is delivered as a forced plugin output style, not a `SessionStart` hook. The scout agent skips project rule files and has a turn cap. |
| D15 | Layout rule: every file a skill reads sits inside that skill's own folder and is linked relatively. Files only one harness reads are kept apart. |
| D16 | The plugin must install on other machines from git. `README.md` documents install, update and removal for both harnesses. |

## 4. Behavior

### 4.1 Always-on layer

One text, loaded at the start of every session, carries two things.

**Router**

- Coding task → `craft:build`.
- Bug, failing test, unexpected behavior, performance regression → `craft:debug`.
- Code that must be located or understood across many files → `craft:scout`.
- Anything else (a question, an explanation) → answer directly, no workflow.
- Subagents ignore the always-on text and follow their brief.

**Concise rules**

- Chat is terse: answer first, no greeting, hedging, recap or closing offer. Fragments are allowed. Code, commands, paths, numbers and error text stay verbatim. Negations and limits (`not`, `never`, `only`, `except`) are never dropped.
- Plain full sentences are required for: questions and options put to the user, design reports, specs, plans, commit messages, pull-request text, security warnings, confirmations of irreversible actions, and ordered multi-step instructions.
- The user can say "normal mode" to suspend terse output for the session.
- No per-turn reminder is injected. One is added later only if drift is observed.

### 4.2 Tiers

`craft:build` proposes a tier with a one-line reason before any code is edited. The user confirms or overrides.

| Tier | When | Flow |
|---|---|---|
| trivial | At most 2 files and no design decision | TDD when behavior changes, then a self-check against `core.md` |
| small | One component, at most 3 tasks | One brainstorm round → design report (gate) → branch and one combined spec-and-plan file (gate) → choice of execution mode (gate) → execute → branch review → pull request |
| full | Anything larger or ambiguous | The six phases in 4.3 |

The trivial tier creates no branch, spec or plan, and commits only when the user asks.

If a task proves larger than its tier while in progress, the agent stops and proposes the higher tier.

### 4.3 Phases of the full tier

A gate passes only on the user's explicit approval. A change request loops back inside the same phase. No phase of the chosen tier is skipped.

**Phase 1 — Discovery (business brainstorm)**

- Covers goal and users, scope and non-goals, business rules, edge cases and failure behavior, acceptance criteria, and constraints (performance, security, compatibility).
- When a question depends on facts in the code base, scouts run first so the question is informed.
- Questions come in batches of at most four, each with options and a recommendation.
- The phase ends when no business question is open.

**Phase 2 — Design (architecture brainstorm)**

- Two or three approaches with trade-offs and a recommendation. When only one approach is reasonable, the agent says so instead of inventing alternatives.
- Then: components and their responsibilities, layer boundaries and dependency direction, data flow, data model, external contracts, error-handling strategy, test strategy outline.
- High-level only. Class-level design belongs to the plan.
- Ends with the **design report** in chat and an explicit request to read it carefully. **Gate.**

**Phase 3 — Spec**

- The agent asks: new worktree or current checkout. It then creates the branch.
- It writes `docs/dev/<YYYY-MM-DD>-<slug>/spec.md` with these sections: context, goals and non-goals, business rules, acceptance criteria, architecture, contracts, error handling, test strategy, open questions.
- It self-checks the spec for gaps, contradictions and placeholders, then commits it. **Gate.**

**Phase 4 — Plan**

- The agent reads the spec and the relevant references, and dispatches scouts when it needs facts.
- It asks the code-level design decisions: class and module structure, interfaces and abstractions, naming, patterns, data structures, error-handling strategy. Each comes with a recommendation and a plain-text class diagram that marks what is new and what changes.
- It writes `plan.md` next to the spec. Tasks are ordered by dependency and each task leaves the test suite green.
- Each task holds:
  - id, goal and a checkbox;
  - files to create or modify;
  - class diagram and method signatures;
  - the chosen design pattern with the present-day problem it solves, or "none needed";
  - the unit and integration test-case list: happy path, boundaries, invalid input, error paths, and each real collaboration across a boundary;
  - the references the builder and reviewer must load;
  - complexity (`normal` or `complex`) and dependencies;
  - real code only for parts that are hard to get right.
- Self-check: every spec requirement and acceptance criterion maps to a task; every task has test cases; no placeholder remains. Then commit. **Gate.**

**Phase 5 — Execute**

- The agent recommends subagent-driven or inline execution and the user chooses. Default rubric: subagent-driven for four or more tasks, independent tasks, or an already large session context; inline for up to three small, tightly coupled tasks.
- Tasks run one at a time. The per-task loop is the same in both modes:
  1. Write the failing test and watch it fail for the right reason.
  2. Write the minimum code that passes.
  3. Refactor while green.
  4. Run the task's tests plus the project's lint and type check.
  5. Self-check against `core.md`.
  6. Commit.
  7. A fresh reviewer, with no memory of the implementation, reviews the task diff against the task's spec section, the references the task names, and the test-case list.
  8. Fix findings in a follow-up commit and re-review. After two fix rounds the agent escalates to the user.
  9. Tick the task in `plan.md`.
- In inline mode the main session is the builder; the reviewer is still a fresh subagent.
- A task passes when the reviewer reports no blocker or major finding.
- The builder never skips, disables or weakens a test to get green. It never claims a result without running the command in the same step and reading the output.
- When the plan proves wrong, the builder stops and reports instead of improvising a design change.
- A test that fails for an unexpected reason hands off to `craft:debug`.

**Phase 6 — Finish**

- Run the full test suite, lint and type check.
- Whole-branch review. On Claude Code the built-in `/code-review` (correctness bugs) and the plugin's reviewer in branch scope (spec compliance and principles) run in parallel; results merge into one deduplicated list, most severe first. On Antigravity the plugin's reviewer covers bugs as well.
- Findings are fixed in severity order. A finding the agent disagrees with is reported with its reasoning, never silently dropped.
- The agent asks before pushing and before opening the pull request. It never merges.
- The pull request follows the repository's own rules first (pull-request template, CONTRIBUTING, commit lint, branch naming, `CLAUDE.md` or `AGENTS.md`), then `git-github.md`.

### 4.4 Resuming

State lives in files. When `plan.md` exists with unticked tasks, `craft:build` resumes at the first unticked task. A phase name passed as an argument enters the flow at that phase.

Only a spec or plan that the current branch adds to the default branch is resumed, so a finished feature's files on the default branch never capture a new task. A spec, a plan or a combined file carries `Status: draft` until its gate passes, and a draft resumes at its gate. A request that is not about the unfinished work makes the agent ask whether to resume or to start the new request.

### 4.5 Git rules

- One branch per spec, created in phase 3. The name follows the repository's convention, otherwise `<type>/<slug>`.
- One commit per task once its tests pass; review fixes land as follow-up commits. Messages follow the repository's convention, otherwise Conventional Commits.
- No push, force-push or merge without the user's explicit confirmation.

### 4.6 Project conventions win

Where an established project convention or project rule file differs from a plugin reference, the project wins. The agent reads the file it edits and one neighbor before writing.

## 5. Skills

### 5.1 `craft:build`

The orchestrator: tiers, phase order, gates, resume rule. It stays thin and reads one phase file at a time.

### 5.2 `craft:debug`

- **Trigger:** bug, failing test, unexpected behavior, flaky test, performance regression.
- **Process:** reproduce → minimize → gather evidence → rank hypotheses by evidence → test one variable at a time → confirm the root cause → write a failing regression test → fix at the root → verify → look for sibling bugs.
- **Rules:** no fix is proposed before evidence supports a root cause. After three failed fixes the agent stops and questions the design with the user.
- **Technique catalog**, researched online and indexed by symptom: bisection, delta debugging, working-versus-broken comparison, instrumentation at component boundaries, flaky tests and races, performance, memory.
- **Hand-off:** the fix runs as a trivial or small `craft:build` task, regression test first.

### 5.3 `craft:scout`

- **Dispatch or search inline:** a known file or symbol is searched inline. An unknown location, a broad sweep or a multi-file trace is dispatched.
- **Model tier by question:** fast to locate, list or map; balanced to trace a flow or explain behavior across modules; strongest for root-cause or architecture reasoning.
- **Brief template:** goal, what is known and ruled out, scope, the questions, the output format, read-only.
- **Output:** `path:line — fact` rows and a conclusion of at most five lines. No fix proposals unless asked. Unverified claims are marked.
- **Fan-out:** independent questions go out in one batch, at most three scouts unless the user asks for more.

## 6. Roles and models

Role instructions live in brief files so both harnesses dispatch from the same text. A dispatch passes paths (spec, plan, task id, brief, references), never pasted content.

| Role | Does | Returns |
|---|---|---|
| scout | Read-only investigation | Rows plus short conclusion (5.3) |
| builder | One plan task with TDD | Status (done, blocked, needs decision), files changed, tests added with counts, commit hash, deviations from the plan |
| reviewer | Task scope or branch scope, set by the dispatch | Findings as `path:line — severity — problem — fix` and a verdict; severities are blocker, major, minor |

| Role | Default tier | Raised when |
|---|---|---|
| scout | fast | Per the rubric in 5.3 |
| builder | balanced | strongest for a task flagged `complex` |
| reviewer, task scope | balanced | strongest for a task flagged `complex` |
| reviewer, branch scope | session model | — |

## 7. References

All references live in `skills/build/references/`, are researched online and cite their sources. Every file has the same shape: rules as imperatives first, then bad-and-good examples, then when not to apply the rule, then sources. Principle files give examples in TypeScript and Python; stack and SDK files use their own language.

| File | Covers |
|---|---|
| `core.md` | One page of imperatives distilled from every topic, including the failure modes typical of LLM-written code (invented APIs, swallowed errors, fake success values, speculative abstraction, dead code) |
| `clean-code.md` | Naming, functions, comments, formatting, error handling |
| `solid-oop.md` | SOLID, composition over inheritance, encapsulation, tell-don't-ask |
| `clean-architecture.md` | Layers, the dependency rule, ports and adapters, boundaries, where frameworks belong |
| `design-patterns.md` | A selection guide: problem → pattern → when not to use it |
| `pragmatic-engineering.md` | Pragmatic Programmer practices, KISS, YAGNI, right-sizing, signs of over-engineering |
| `testing.md` | The TDD cycle, unit versus integration, test-case enumeration, test doubles, determinism, anti-patterns |
| `rest-api.md` | Resources, methods, status codes, error format, pagination, versioning, idempotency, security |
| `backend.md` | Configuration, boundary validation, transactions, concurrency, retries and timeouts, observability, migrations, performance |
| `git-github.md` | Branch naming, atomic commits, commit messages, pull-request size and description, where to find repository rules |
| `stacks/typescript.md` | Language idioms shared by all TypeScript work: types, narrowing, errors, async, modules |
| `stacks/nestjs.md` | Modules, providers and dependency injection, controllers, pipes, guards, interceptors, exception filters, the testing module |
| `stacks/react.md` | Components, hooks, state, effects, React Testing Library |
| `stacks/nextjs.md` | App Router, server and client components, data fetching, caching, server actions; loaded together with `react.md` |
| `stacks/angular.md` | Standalone components, signals, dependency injection, RxJS, change detection, TestBed |
| `stacks/js-testing.md` | Jest and Vitest practice: mocks, timers, async tests, limits of snapshots |
| `stacks/python.md` | Idioms, typing, errors, async, pytest practice (fixtures, parametrization, monkeypatching) |
| `stacks/fastapi.md` | Routers, dependencies, Pydantic models, async database access, testing through the HTTP client |
| `agents/agent-principles.md` | Workflow versus agent, tool design, context engineering, guardrails, evaluation, cost control |
| `agents/google-adk.md` | Google ADK practice |
| `agents/vercel-ai-sdk.md` | Vercel AI SDK practice |

**Load policy**

- `core.md`: every builder and reviewer, in every tier.
- Topic files: only those the plan task names. The plan phase reads the relevant ones while making code-level decisions.
- Stack files: only those that match the project's dependency manifest, and of those only the ones the plan task names.
- SDK files: only when the project's dependency manifest includes that SDK.
- A stack with no bundled file: the plan phase looks up the official documentation once and records the conventions in the plan header.

**Pattern rule.** A pattern with no present-day problem behind it is a review finding. "None needed" is a valid answer.

## 8. Token budgets

| Item | Budget |
|---|---|
| Always-on text (`rules/AGENTS.md`) | 40 lines |
| Each skill description | 50 words |
| `craft:build` skill file; each phase file | 120 lines each |
| `craft:debug` skill file | 120 lines |
| `craft:scout` skill file | 80 lines |
| Each brief | 60 lines |
| `references/core.md` | 80 lines |
| Every other reference file | 300 lines |

Further rules: plans carry no code bodies except tricky parts; one reviewer per task; at most two fix rounds; subagent reports follow the fixed formats in section 6. On Claude Code the scout does not load project rule files (`omitClaudeMd`) and stops at a turn cap (`maxTurns`); builder and reviewer keep the project rules because they must follow them.

## 9. Architecture

```
craft (this repository)
  README.md               install, update and removal on both harnesses
  .claude-plugin/         plugin.json, marketplace.json
  .antigravity-plugin/    plugin.json
  rules/AGENTS.md         the always-on text (router + concise rules); Antigravity loads it
  claude/                 everything only Claude Code reads, wired by its manifest
    output-styles/craft.md   the same always-on text as a forced output style
    agents/                  thin wrappers (tools, default model) over the briefs
  skills/
    build/                SKILL.md, phases/, briefs/, references/ (section 7)
    debug/                SKILL.md, references/ (technique catalog)
    scout/                SKILL.md, brief.md
  checker/, tests/        structural check (a Python package) and its tests, section 10
  docs/dev/               specs and plans for this repository itself
```

**Layout rule.** Every file a skill reads sits inside that skill's own folder and is linked relatively, so no path depends on a harness variable or on the machine. Files only one harness reads are kept apart: `claude/` for Claude Code, `rules/` for Antigravity. There is no root `agents/` folder, because Antigravity would load it in its own format.

**Single source.** Each role brief and each principle exists once. The always-on text has one source, `rules/AGENTS.md`; the output style repeats its body, and the structural check fails when the two differ. Skills use action wording ("ask the user", "dispatch a subagent") and name no harness tool.

**Harness differences**

| Capability | Claude Code | Antigravity |
|---|---|---|
| Manifest | `.claude-plugin/` | `.antigravity-plugin/` |
| Always-on text | Plugin output style with `force-for-plugin: true`; it applies whenever the plugin is enabled and overrides any output style the user selected | `rules/AGENTS.md` loads natively |
| Skills | `skills/*/SKILL.md` | The same files |
| Install | Marketplace from a local clone or a git URL, then `claude plugin install` | Plugin folder under `~/.gemini/config/plugins/`, discovered automatically; the folder name is the install identifier |
| Subagent roles | `claude/agents/` wrapper plus brief; the scout wrapper sets `omitClaudeMd` and `maxTurns` | Built-in subagent types plus brief: read-only type for scout and reviewer, full type for builder |
| Model tiers | fast = Haiku, balanced = Sonnet, strongest = Opus | Session model until per-subagent choice is confirmed |
| Questions | Question dialog (`AskUserQuestion`) | `ask_question` dialog |
| Final review | Built-in `/code-review` plus reviewer | Reviewer, with a bug-hunt section |
| Tool mapping | A few lines inside the always-on text name the dispatch and question tools of each harness | The same lines |

Exact file placement and file formats are code-level decisions for the plan.

## 10. Validation

- **Structural check** (`uv run python -m checker .`): every budget in section 8; the required frontmatter of the skills, the output style and the agent files; every target of a Markdown link and every path the Claude Code manifest names exists; every reference file has a rule-ID prefix and, except `core.md`, the four required parts; the output style body equals `rules/AGENTS.md`; and no file contains a machine-specific absolute path. Limits of the Markdown reading: a fence counts only when it is indented at most three spaces and not behind `>`, so example code that is indented four or more spaces, or quoted, is read as prose; a fence on a list-marker line hides the rest of the file; a link inside an inline code span is ignored; a path written in backticks is not checked.
- **Fresh-machine install:** on a machine that never had the plugin, install it on each harness from a git clone by following `README.md` only.
- **Trial on Claude Code:** one real task per tier.
- **Trial on Antigravity:** one small-tier task, run by the owner, because the Antigravity CLI is not available to the build session.

## 11. Acceptance criteria

1. The plugin installs on Claude Code from the local marketplace and lists `craft:build`, `craft:debug` and `craft:scout`.
2. The plugin installs on Antigravity as a native plugin; its skills are found and its rule loads.
3. In a new session, a coding request makes the agent propose a tier before it edits any code.
4. A full-tier run stops at each gate (design report, spec, plan, choice of execution mode), asks the worktree question, creates the branch, writes the spec and plan at the agreed path, and asks code-level decisions before it writes the plan.
5. Execution asks for the mode with a recommendation. For every task a failing test precedes the implementation, a fresh reviewer runs, and the task is ticked in `plan.md`.
6. Finish produces one merged findings list and neither pushes nor opens a pull request without confirmation.
7. A bug report routes to `craft:debug`; no fix is proposed before root-cause evidence, and the regression test comes first.
8. A scout dispatch uses the tier the rubric prescribes and returns the fixed output format.
9. Chat replies follow the concise rules; questions, specs and plans use full sentences.
10. With superpowers, caveman and the guard skills disabled, a full-tier run still completes.
11. The structural check (`uv run python -m checker .`) passes.
12. `README.md` gives install, update and removal steps for Claude Code and for Antigravity, starting from a git clone on a machine that never had the plugin. Every command in it has been run successfully.
13. No file in the plugin contains a machine-specific absolute path.

## 12. Cutover

After the trials pass, and each step only after the owner confirms it:

1. Disable, then remove superpowers and caveman on Claude Code, and superpowers on Antigravity.
2. Remove the guard skills.
3. Trim the global `CLAUDE.md`: its review, delegation, class-diagram and engineering-mindset rules move into the plugin, and its references to `clean-code-guard`, `cavecrew` and superpowers are deleted.

## 13. Assumptions to verify in the plan phase

- **A1** Claude Code plugin formats: manifest, marketplace file, hook schema, agent and skill frontmatter. Confirmed against the Claude Code docs on 2026-12-18: a single-plugin repository uses `"source": "./"` in its marketplace file; a local-path marketplace is loaded in place, so edits apply at the next session or on `/reload-plugins`; `SessionStart` output becomes context (10,000-character cap) and can fire again after compaction; the caller can override an agent's model per dispatch.
- **A2** Antigravity behavior: native manifest, `rules/AGENTS.md` as an always-on rule, skill discovery, built-in subagent types. Source: superpowers' recorded probes against `agy` 1.3.1. Checked on the owner's machine on 2026-12-18: installed plugins sit in `~/.gemini/config/plugins/<name>/` with a `plugin.json` and a `skills/` folder, which matches. Antigravity's own built-in documentation on that machine confirms the rest: a plugin folder holds `plugin.json`, `skills/`, `agents/`, `rules/AGENTS.md` and a root `hooks.json`; `rules/AGENTS.md` is always on while the plugin is enabled; a folder under `~/.gemini/config/plugins/` is discovered automatically and enabled by default; unknown manifest fields are discarded. Checked on 2026-12-20 on the owner's machine, through Antigravity's command line (`agy`) at the owner's request: `agy plugin validate` passes for the repository with one warning (no `version`, which only the marketplace listing needs) and reports 3 skills and 1 rule; a clone in the plugin folder is listed as `craft (enabled)` with no change to the config by hand; a new print-mode session names the skills `build`, `debug` and `scout` and holds the rule text once; a small coding request is answered with a tier proposal and no edit. Removing the folder takes the plugin off the list. Not run: a small task to its end on Antigravity.
- **A3** A skill can resolve plugin-level files (`references/`, `harness/`, briefs) by path on both harnesses. Confirmed on Claude Code: `${CLAUDE_PLUGIN_ROOT}` is substituted in skill and agent content. That variable does not exist on Antigravity, so the layout rule in section 9 avoids it: skills link only to files in their own folder, which is also the pattern Antigravity's documentation prescribes. The trial confirms a skill can open its own sub-files.
- **A4** Whether Antigravity lets a dispatch choose the subagent's model. Its documentation tells migrations to drop the `model` field, so the working assumption is no.
- **A5** Neither harness loads the other's files, and neither loads the always-on text twice. Antigravity does load a root `agents/` folder in its own format, which is why Claude Code's agent wrappers and output style live under `claude/` and its manifest points at them. To verify: Claude Code ignores `rules/` and `.antigravity-plugin/` (its docs are silent; `claude plugin validate` is the check), and the custom `agents` and `outputStyles` paths in its manifest work. If either harness still trips, the fallback is a small script that stages a per-harness copy. Verified on Claude Code 2.1.352 on 2026-12-18: `claude plugin validate .` raises nothing about `rules/`, `claude/` or `.antigravity-plugin/`; the custom `outputStyles` path is picked up as `craft:craft`; a headless session reported its heading once and quoted the text. The `agents` key accepts individual `.md` files only, not a folder, and a custom value replaces the default folder; that path was verified for the scout agent file in task 6, where `./claude/agents/scout.md` loads as `craft:scout` and a dispatch overrides its default model per tier (`haiku`, `sonnet` and `opus` observed); task 13 repeats the check for the builder and reviewer files.
- **A6** The forced output style behaves as documented: `force-for-plugin: true` applies it on install, and Claude Code's default coding instructions stay in force alongside it. If either fails, the fallback is a `SessionStart` hook that prints `rules/AGENTS.md`. Verified on Claude Code 2.1.352 on 2026-12-18 with the plugin loaded through `--plugin-dir`: a headless session quoted the always-on text and listed the three skills, with no output style selected by hand. A second session reported `craft:craft` as its output style and did not hold the text of the owner's own selected style. Behavior after a real install is checked in task 15. That the coding instructions stay in force rests on the documented `keep-coding-instructions: true`; it was not tested separately.
- **A7** A session can read the plugin's own files (phase files, briefs, references) from a project outside the plugin folder. Checked in task 13 on Claude Code 2.1.352 on 2026-12-19 with headless sessions: in the `auto` permission mode the read is allowed; in the `default` and `acceptEdits` modes it needs a grant, also for a file of an installed plugin under `~/.claude/plugins/cache/` and also after its skill was loaded, so a headless or background run is denied and an interactive run prompts. The README (task 15) therefore gives the permission rule that allows reads of the plugin folder, and a subagent that cannot read its brief replies `NO BRIEF` with the reason, which the dispatching skill reports to the user. Checked in task 15 on the same version: a `Read(~/<plugin folder>/**)` rule under `permissions.allow` lets the main session and a dispatched subagent read the files in the `default` and `acceptEdits` modes. An install from GitHub is loaded from `<config folder>/plugins/cache/craft/craft/<commit>`, and an install from a local clone is loaded from the clone itself; both were observed with a separate config folder (`CLAUDE_CONFIG_DIR`), where the install, update, disable, enable, uninstall and marketplace-removal commands of the README were run. Checked on 2026-12-20 with the plugin installed from the GitHub branch into the real config, in logged-in headless sessions: in the `default` mode a read of an installed plugin file is denied without the rule and allowed with `Read(~/.claude/plugins/cache/craft/**)`, for the main session and for a dispatched scout; in the `auto` mode a task ran through the build skill and read its phase file from the installed copy. The plugin was uninstalled afterwards.
- **A8** Whether Antigravity's read-only `research` subagent can run `git diff` and `git log`, which the reviewer needs to see a diff. Checked on 2026-12-20 in a print-mode session in the `auto` mode: a `research` subagent, dispatched with `invoke_subagent`, ran `git diff HEAD~1 --stat` in a scratch repository and returned the exact output. So the reviewer stays on the `research` type. Not run: `git log`, which is the same kind of read-only command. In a mode that asks before a command, a print-mode session denies it, because nobody can answer the prompt.

## 14. Open questions

None open. The framework question was answered on 2026-12-18 and is recorded in D10 and section 7.
