# craft plugin — implementation plan

| | |
|---|---|
| Status | Approved |
| Spec | [spec.md](spec.md) |
| Branch | `feat/craft-v1` |
| Commits | Conventional Commits, one per task, review fixes as follow-up commits |

## Commands

| Purpose | Command |
|---|---|
| Unit and integration tests of the checker | `uv run pytest` |
| Structural check of the plugin | `uv run python -m checker .` |
| Claude Code manifest validation | `claude plugin validate .` |
| Show the plugin's inventory and token cost without installing it | `claude --plugin-dir . plugin details craft@inline` |
| Run one session with the plugin, without installing it | `claude --plugin-dir .` |

`--strict` is not used: it turns warnings into errors, and the deliberately absent `version` (C8) is a warning.

Python 3.11 or later, standard library only at runtime. `pytest` is the single development dependency, declared in `pyproject.toml`. The owner decided on 2026-12-20 that this repository declares no linter, although the Python reference asks projects to (PY-11, PY-29), and that the reference names Ruff only and no type checker; `uvx ruff check checker tests` and `uvx mypy --strict checker` pass when run by hand.

## Code-level decisions

Decided with the owner:

- **C1 Checker.** Python, one class per rule, pytest tests per rule.
- **C2 Small tier.** A dedicated `phases/small.md`, which hands off to the shared execute and finish files.
- **C3 Rule IDs.** Every rule in a reference carries a prefixed ID. Plan tasks and review findings cite it.
- **C4 Briefs.** A dispatch names the brief file and the agent reads it first. Claude Code agent files hold settings only.

Defaults proposed here, approved with this plan:

- **C5 Contract.** Dispatches and reports are fixed key–value blocks (below), not prose.
- **C6 Test-first for markdown.** Each content task first adds its file paths to the checker's required-files list, which makes the check fail, then writes the files until the check passes.
- **C7 CI.** GitHub Actions runs the tests and the checker on every push and pull request.
- **C8 Versioning.** Manifests carry no pinned `version` until the first release, so an install tracks the git commit.
- **C9 Debug catalog.** One file, split by symptom only if it outgrows its budget.
- **C10 Reference authoring.** Each reference is drafted from online sources, then checked by a fresh reviewer against those sources. A rule lives in exactly one file; other files cite its ID.

### Checker design

Everything is new.

```
checker/
  Violation          «frozen dataclass»  path, line, rule, message
  Repo                                    root
                                          files(pattern) -> list[Path]
                                          read(path) -> str
                                          exists(path) -> bool
                                          is_file(path) -> bool
  MarkdownDoc        «value object»       frontmatter, body, body_start_line, headings,
                                          relative_links, line_count, lines_outside_code
                                          parse(text) -> MarkdownDoc        (classmethod)
  Check              «interface»          name
                                          run(repo) -> list[Violation]
     ├─ RequiredFilesCheck(paths)
     ├─ LineBudgetCheck(budgets)
     ├─ SkillFrontmatterCheck(max_description_words)
     ├─ LinkCheck
     ├─ PortablePathCheck
     ├─ ReferenceShapeCheck
     ├─ RuleIdCheck(prefixes, references_glob)
     ├─ AlwaysOnParityCheck
     ├─ ManifestPathsCheck(manifest, keys)
     └─ RequiredFrontmatterCheck(requirements)
  run_checks(checks, repo) -> list[Violation]            (function)
  config                                  BUDGETS, REQUIRED_FILES, ID_PREFIXES
                                          build_checks() -> list[Check]
  __main__                                main(argv) -> int

run_checks ──uses──> Check ──uses──> Repo, MarkdownDoc
every Check returns Violation
```

After the whole-branch review: `Check` is declared next to its consumer, `run_checks`, so `Violation` depends on nothing; the `Runner` class, which held one loop, became that function; two checks were added, for the paths the Claude Code manifest names and for the frontmatter keys of the output style and the agent files.

- **Pattern: Strategy.** One `Check` per rule. The present problem: independent rules (eight at first, ten now) that must be added, tested and reported the same way. No registry and no dynamic loading; `config.build_checks()` lists them explicitly.
- **Error handling.** A problem in the content, including a file that cannot be parsed, becomes a `Violation`. A programming error propagates with its traceback. Exit codes: 0 clean, 1 violations, 2 usage error.
- **Output.** One line per violation: `path:line: rule: message`.

### File map of the plugin

```
rules/AGENTS.md ─ routes ─> skills/build/SKILL.md ─ reads one ─> phases/{1-discovery … 6-finish, small}.md
                                                  ─ dispatches ─> briefs/{builder,reviewer}.md ─ read ─> references/**
                ─ routes ─> skills/debug/SKILL.md ─ reads ─────> references/techniques.md
                ─ routes ─> skills/scout/SKILL.md ─ dispatches ─> brief.md
claude/output-styles/craft.md              body equals rules/AGENTS.md
claude/agents/{scout,builder,reviewer}.md  settings only
```

### Dispatch and report contract

```
Read the BRIEF file first and follow it. If you cannot read it, reply `NO BRIEF: <reason>` and stop.
ROLE: builder | reviewer | scout
BRIEF: <absolute path of the brief>
WORKDIR: <absolute path>  builder, reviewer: the checkout that holds the branch
SPEC: <absolute path>     builder, reviewer
PLAN: <absolute path>     builder, reviewer
TASK: <id>                builder; reviewer in task scope
SCOPE: task | branch      reviewer
DIFF: <base>..<head>      reviewer
BUG_HUNT: yes | no        reviewer in branch scope
REFS: <absolute paths>    core.md first
FINDINGS: <finding lines> builder in a fix round; reviewer in a re-review
GOAL / KNOWN / SCOPE / QUESTIONS    scout
```

| Role | Report |
|---|---|
| builder | `STATUS: done \| blocked \| needs-decision`, `FILES:`, `TESTS: <n> added, <passed>/<total> pass`, `COMMIT:`, `DEVIATIONS:`, and `REASON:` when not done |
| reviewer | One line per finding, `path:line — severity — ID: problem — fix`, then `VERDICT: approve \| changes-required`. A re-review starts with `path:line — severity — closed \| open` for each earlier finding, and an open blocker or major finding keeps the verdict at `changes-required` |
| scout | Rows of `path:line — fact`, then `CONCLUSION:` of at most five lines |

### Rule-ID prefixes

| File | Prefix | File | Prefix |
|---|---|---|---|
| `clean-code.md` | CC | `stacks/typescript.md` | TS |
| `solid-oop.md` | OOP | `stacks/nestjs.md` | NEST |
| `clean-architecture.md` | ARCH | `stacks/react.md` | REACT |
| `design-patterns.md` | PAT | `stacks/nextjs.md` | NEXT |
| `pragmatic-engineering.md` | PRAG | `stacks/angular.md` | NG |
| `testing.md` | TEST | `stacks/js-testing.md` | JST |
| `rest-api.md` | REST | `stacks/python.md` | PY |
| `backend.md` | BE | `stacks/fastapi.md` | FAPI |
| `git-github.md` | GIT | `agents/agent-principles.md` | AGENT |
| `core.md` (LLM failure modes only) | LLM | `agents/google-adk.md` | ADK |
| | | `agents/vercel-ai-sdk.md` | AISDK |

IDs are never renumbered. `core.md` cites the IDs of the rules it distills and defines only the `LLM-n` rules itself.

## Tasks

Until task 12 lands there are no plugin references. Builders and reviewers of tasks 1–4 follow the owner's global rules.

### Task 1 — Checker core  `[x]`

- **Goal:** the checker's model, file access, markdown parser, runner and command line, with no rules yet.
- **Files (create):** `pyproject.toml`, `.gitignore`, `checker/__init__.py`, `checker/model.py` (`Violation`, `Check`), `checker/repo.py`, `checker/markdown.py`, `checker/runner.py`, `checker/config.py`, `checker/__main__.py`, `tests/checker/test_markdown.py`, `test_repo.py`, `test_runner.py`, `test_cli.py`.
- **Design:** as in "Checker design".
- **Pattern:** Strategy, introduced here through the `Check` interface.
- **Unit tests:**
  - `MarkdownDoc.parse`: no frontmatter; frontmatter with `name` and `description`; quoted values; unterminated frontmatter raises a parse error; headings with level and line number; relative links with line number; external, `mailto` and anchor-only links ignored; headings and links inside fenced code ignored; `line_count`.
  - `Repo`: `files` returns sorted matches and skips `.git`, `.venv`, `node_modules`; `read`; `exists`.
  - `run_checks`: no checks gives no violations; violations keep check order; an exception inside a check propagates.
- **Integration tests:** the command line on a clean fixture tree exits 0; on a tree with a violation exits 1 and prints `path:line: rule: message`; with no path argument exits 2.
- **Complexity:** normal. **Depends on:** none.

### Task 2 — Structural checks  `[x]`

- **Goal:** the five checks that need no knowledge of reference content.
- **Files (create):** `checker/checks/required_files.py`, `line_budget.py`, `skill_frontmatter.py`, `links.py`, `portable_paths.py`, one test file per check, `tests/checker/fixtures/`. **Modify:** `checker/config.py`.
- **Unit tests:**
  - `RequiredFilesCheck`: all present; one missing; empty list.
  - `LineBudgetCheck`: under budget; exactly at budget passes; one line over fails and reports both numbers; a pattern matching several files; a file with no budget is ignored; the first matching budget wins, so `core.md` at 80 beats the 300-line default.
  - `SkillFrontmatterCheck`: valid; no frontmatter; no `name`; no `description`; `name` differs from the folder; description of 50 words passes and 51 fails; multi-line description fails.
  - `LinkCheck`: sibling target exists; missing target; target with `#anchor`; a link that leaves the skill's folder fails for files under `skills/<name>/`; files outside `skills/` may link anywhere in the repository; absolute-path link fails.
  - `PortablePathCheck`: `/Users/…`, `/home/…` and `C:\Users\…` fail with the line number; `~/…` passes; `docs/dev/` and `tests/` are out of scope.
- **Integration test:** a fixture plugin with one violation of each kind reports all five.
- **Complexity:** normal. **Depends on:** 1.

### Task 3 — Content checks  `[x]`

- **Goal:** the three checks that know the reference format and the always-on text.
- **Files (create):** `checker/checks/reference_shape.py`, `rule_ids.py`, `always_on_parity.py`, one test file per check. **Modify:** `checker/config.py`.
- **Unit tests:**
  - `ReferenceShapeCheck`: the four sections (Rules, Examples, When not to apply, Sources) in order pass; one missing; wrong order; `core.md` and the debug catalog are exempt.
  - `RuleIdCheck`: unique IDs pass; duplicate ID; prefix that does not match the file; numbering gaps allowed; an ID cited in any plugin file but defined nowhere; a reference with no rule; an ID inside fenced code ignored.
  - `AlwaysOnParityCheck`: equal bodies pass, frontmatter and trailing whitespace ignored; a differing line fails and reports the first difference; either file missing fails.
- **Integration test:** the fixture plugin extended with one violation of each kind reports all three.
- **Complexity:** normal. **Depends on:** 2.

### Task 4 — CI  `[x]`

- **Goal:** tests and checker run on every push and pull request.
- **Files (create):** `.github/workflows/check.yml`.
- **Verification:** the workflow run for the pushed commit is green.
- **Complexity:** normal. **Depends on:** 3.

### Task 5 — Plugin skeleton and harness verification  `[x]`

- **Goal:** prove both harnesses load the plugin as the spec assumes, before any content is written. Resolves assumptions A2, A5 and A6.
- **Files (create):** `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.antigravity-plugin/plugin.json`, `rules/AGENTS.md`, `claude/output-styles/craft.md`, `skills/build/SKILL.md`, `skills/debug/SKILL.md`, `skills/scout/SKILL.md`. **Modify:** `checker/config.py` (required files), `README.md`, `spec.md` section 13.
- **Content:**
  - The always-on text in full: router, concise rules, "normal mode", and the few lines naming each harness's dispatch and question tools. At most 40 lines.
  - The Claude manifest points `outputStyles` at `claude/output-styles/`. Tasks 6 and 13 add each agent file to `agents` when they create it. The output style sets `force-for-plugin: true` and keeps Claude Code's coding instructions.
  - Each skill file has final frontmatter and a one-paragraph body; tasks 6, 7 and 14 write the bodies.
- **Verification on Claude Code:** checker green; `claude plugin validate .` reports no error; with the plugin loaded through `--plugin-dir`, a new session lists `craft:build`, `craft:debug`, `craft:scout`, applies the output style, and holds the always-on text once. A real install waits for task 15, because an enabled plugin changes every session at once.
- **Verification on Antigravity (owner's machine):** with the folder in place as `~/.gemini/config/plugins/craft`, the plugin appears, the rule loads once, the three skills are found, and nothing in `claude/` or `.claude-plugin/` causes an error.
- **Outcome handling:** record the results in spec section 13. If an assumption fails, apply the fallback the spec names and report it before continuing.
- **Complexity:** complex. **Depends on:** 3.

### Task 6 — Scout skill  `[x]`

- **Goal:** `craft:scout` as specified in spec 5.3.
- **Files (create):** `skills/scout/brief.md`, `claude/agents/scout.md`. **Modify:** `skills/scout/SKILL.md`, `.claude-plugin/plugin.json`, `checker/config.py`.
- **Content:** dispatch-or-inline rule; tier rubric with one example per tier; brief template; output format; fan-out cap. The Claude agent file sets read-only tools, the fast model, `omitClaudeMd` and `maxTurns`.
- **Verification:** checker green; one trial dispatch per tier on this repository returns the fixed output format.
- **Complexity:** normal. **Depends on:** 5.

### Task 7 — Debug skill  `[x]`

- **Goal:** `craft:debug` as specified in spec 5.2, researched online.
- **Files (create):** `skills/debug/references/techniques.md`. **Modify:** `skills/debug/SKILL.md`, `checker/config.py`.
- **Content:** the process, the evidence-before-fix rule, the three-failed-fixes stop rule, the hand-off; a catalog indexed by symptom with, per technique, when to use it, the steps, and its source.
- **Starting sources:** Zeller, *Why Programs Fail* (scientific method, delta debugging); Agans, *Debugging: The 9 Indispensable Rules*; the `git bisect` documentation; the Google SRE book on troubleshooting; Google Testing Blog on flaky tests; Gregg's USE method for performance.
- **Verification:** checker green; a seeded bug in a scratch project is reproduced, its root cause is evidenced, and a regression test is written before the fix.
- **Complexity:** complex. **Depends on:** 5.

### Tasks 8–11 — References

Common to all four tasks:

- **Shape:** Rules (each with its ID), Examples (bad and good), When not to apply, Sources with URLs. At most 300 lines per file.
- **Test first:** add the paths to the required-files list, then write until the checker passes.
- **Review:** a fresh reviewer checks every rule against its cited source, flags any claim the source does not support, and flags a rule that duplicates one in another file.
- **Modify:** `checker/config.py`.

| Task | Files under `skills/build/references/` | Starting sources | Complexity |
|---|---|---|---|
| **8 Principles** `[x]` | `clean-code.md`, `solid-oop.md`, `clean-architecture.md`, `design-patterns.md`, `pragmatic-engineering.md`, `testing.md` | Martin (*Clean Code*, SOLID, *The Clean Architecture*); Fowler (*Refactoring*, Yagni, test pyramid, *Mocks Aren't Stubs*); Cockburn (hexagonal architecture); Gamma et al. (*Design Patterns*); Hunt and Thomas (*The Pragmatic Programmer*); Metz (*The Wrong Abstraction*); Beck (*Test-Driven Development*) | complex |
| **9 Domain** `[x]` | `rest-api.md`, `backend.md`, `git-github.md` | RFC 9110, RFC 9457, Google AIP, Microsoft and Zalando API guidelines; The Twelve-Factor App, OWASP cheat sheets, Google SRE book; Conventional Commits, GitHub documentation, Google engineering practices | normal |
| **10 Stacks** `[x]` | `stacks/typescript.md`, `nestjs.md`, `react.md`, `nextjs.md`, `angular.md`, `js-testing.md`, `python.md`, `fastapi.md` | The official documentation of each language, framework and test tool | normal |
| **11 Agents** `[x]` | `agents/agent-principles.md`, `google-adk.md`, `vercel-ai-sdk.md` | Anthropic's writing on building agents and context engineering; the official Google ADK and Vercel AI SDK documentation | normal |

All four depend on task 3 and are independent of each other.

### Task 12 — `core.md`  `[x]`

- **Goal:** the one page every builder and reviewer reads.
- **Files (create):** `skills/build/references/core.md`. **Modify:** `checker/config.py`.
- **Content:** the highest-value imperatives, each citing the ID of the rule it distills, plus the `LLM-n` rules for failure modes typical of LLM-written code. At most 80 lines.
- **Verification:** checker green, which includes every cited ID existing.
- **Complexity:** complex. **Depends on:** 8, 9, 10, 11.

### Task 13 — Briefs and Claude agent files  `[x]`

- **Goal:** the builder and reviewer roles of spec section 6.
- **Files (create):** `skills/build/briefs/builder.md`, `skills/build/briefs/reviewer.md`, `claude/agents/builder.md`, `claude/agents/reviewer.md`. **Modify:** `.claude-plugin/plugin.json`, `checker/config.py`.
- **Content:**
  - Builder: the TDD loop, run-before-claim, never weaken a test, stop when the plan is wrong, the report block.
  - Reviewer: task scope and branch scope, what to check in each, the bug-hunt section used when the harness has no built-in review, severities, the report block.
  - Agent files: tools and default model only.
- **Verification:** checker green; one builder dispatch and one reviewer dispatch on a scratch task return valid report blocks.
- **Complexity:** complex. **Depends on:** 12.

### Task 14 — Orchestrator  `[x]`

- **Goal:** `craft:build` as specified in spec 4.2 to 4.6.
- **Files (create):** `skills/build/phases/1-discovery.md`, `2-design.md`, `3-spec.md`, `4-plan.md`, `5-execute.md`, `6-finish.md`, `small.md`. **Modify:** `skills/build/SKILL.md`, `checker/config.py`.
- **Content:** the skill file holds tier selection, the trivial flow, phase order, the gate rule and the resume rule. The spec template lives in `3-spec.md`; the plan and task templates in `4-plan.md`; the dispatch contract in `5-execute.md`.
- **Verification:** checker green; a dry run of each tier on a scratch project stops at every gate.
- **Complexity:** complex. **Depends on:** 6, 7, 13.

### Task 15 — README  `[x]`

- **Goal:** install, update and removal steps that have all been run, and the permission rule that allows reads of the plugin folder (spec A7).
- **Files (modify):** `README.md`.
- **Verification:** every command is executed on this machine for Claude Code; the Antigravity steps are executed on the owner's machine; the status notice is removed.
- **Complexity:** normal. **Depends on:** 14.

### Task 16 — Trials  `[ ]`

- **Goal:** the acceptance criteria of spec section 11, on real tasks.
- **Steps:** on Claude Code, one trivial, one small and one full task in a scratch project with superpowers, caveman and the guard skills disabled for that project; on Antigravity, one small task run by the owner; a fresh-machine install on the owner's second machine.
- **Outcome handling:** each failed criterion becomes a fix commit and a repeated trial.
- **Complexity:** complex. **Depends on:** 15.

### Task 17 — Finish  `[ ]`

- **Goal:** spec phase 6 for this branch.
- **Steps:** full tests and checker; whole-branch review with the built-in `/code-review` and the plugin's reviewer; fixes; then, after the owner confirms, push and open the pull request.
- **Depends on:** 16.

## Spec coverage

| Acceptance criterion | Tasks |
|---|---|
| 1, 2 Install on both harnesses | 5, 15 |
| 3, 4 Tier proposal and gated full run | 14, 16 |
| 5 Execution loop | 13, 14, 16 |
| 6 Finish without unconfirmed push | 14, 16 |
| 7 Debug routing | 7, 16 |
| 8 Scout tiers and format | 6, 16 |
| 9 Concise rules | 5, 16 |
| 10 Self-contained | 16 |
| 11 Checker passes | 1, 2, 3, 4 |
| 12 README | 5, 15, 16 |
| 13 No machine paths | 2 |

Cutover (spec section 12) is not part of this plan. It follows the trials, one confirmed step at a time.

## Cost note

Tasks 7 to 11 research 21 files online. The one docs check run so far used about 147,000 tokens, so this is the expensive part of the build. The complexity flags keep the stack, domain and agent files on the balanced model and reserve the strongest model for the principles, the debug skill, `core.md`, the briefs and the orchestrator.
