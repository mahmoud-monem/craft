# Test-first rules that prove each test

Date: 2026-12-28. Branch: feat/proven-tests. Status: approved. Plan review: none.

## Context and goal

A test that was never seen failing may be unable to fail. Today the builder brief accepts such a test when the report names it, and it accepts a missing module as the first failure. Nothing tells a planner, a builder or a reviewer which tests are not worth writing.

G1 Every test that craft writes has been seen failing at its assertion, or the report says that it was not.
G2 Tests that cannot catch a bug are neither planned nor written.

Non-goals: the order of tests and code (one case at a time stays), the planning and brainstorming phases, the modes of phase 5, and the debug skill.

## Rules and acceptance criteria

R1 A test that passes as soon as it is written is proven: the builder makes the guarded behavior wrong, runs the test, sees it fail, reverses that edit by hand and sees the test pass again. One change may prove several tests. This holds in the trivial tier too (D5).
R2 A test that no change makes fail is rewritten. `DEVIATIONS` names only a test that stays unproven.
R3 A missing function or module, a compile error and an import error do not count as a failing test. The builder first adds the function or module empty, with its signature and a neutral return value, so that the assertion fails. A test that reproduces a crash fails with the runtime error that was predicted. A test that passes against the empty version falls under R1.
R4 No test is written for code that only forwards a call, for the framework's or a library's own behavior, for a constant's value, or for exact wording. Wording or a value that the spec or a contract fixes is still tested, and so is an adapter around an external service. A case that the plan lists is written (D3).
R5 A test double holds every field of the real data. A helper that fills in defaults is fine.
R6 Dropped (D1). It said: a production class gets no method that only tests call.
R7 Dropped (D2). It said: a test that R4 rules out is a `minor` finding, so it starts no fix round.

AC1 A builder whose test passes at once breaks the guarded code, sees the test fail and restores the code. The commit holds nothing of the break.
AC2 A builder of a new module sees an assertion fail before it writes the behavior.
AC3 A planner that lists test cases for a class with a constant and a forwarding method lists no case for either.
AC4 A builder that doubles a typed record gives the double every field, and adds no reset or inspection method to a production class for a test.
AC5 A reviewer reports a useless test as `minor`, and approves when nothing worse is found.
AC6 A rule whose problem does not show with the old text is dropped, and the final report says so.

## Design

R1 to R3 are steps of the builder, so they go into the brief. R4 and R5 are principles that planners, builders and reviewers share, so they become TEST-23 and TEST-24 in `testing.md`, with a short form in `core.md`.

- Class diagram: none. No class or interface changes.
- Existing rule numbers stay, because specs and plans cite them.
- `testing.md`: TEST-1 also names the assertion, so that it does not contradict the brief.
- TEST-11 asks for "the relevant message". TEST-23 says when wording counts, so that the two agree.
- Error handling: none.

## Commands and conventions

- `uv run pytest -q`; `uv run python -m checker .`; `uv run python -m checker.version_raise origin/main`; `uvx ruff check checker tests skills/build/scripts`; `claude plugin validate .`
- [CONTRIBUTING.md](../../../CONTRIBUTING.md): try a rule on the old and the new text in a scratch repository, and write both results into the commit message. No private name and no home path goes into the repository.
- Line budgets: a brief 60 lines, `core.md` 80, `testing.md` 300.
- The change is text, so its test is the trial. No test pins the wording.

## Measured facts

| Fact | How it was measured | Date |
|---|---|---|
| About 90% of the builds of two large runs named a test that was never seen failing | A script over the transcripts of 114 builds: the `DEVIATIONS` part of each report | 2026-12-28 |
| In 23 of 117 builds the first failing run showed only a missing module or name, and no failed assertion | The same transcripts: the output of each test run | 2026-12-28 |
| 9 of 117 reports mention breaking the code to prove a test | The same transcripts: the last message of each build | 2026-12-28 |
| `builder.md` has 59 lines, `reviewer.md` 51, `core.md` 78, `testing.md` 245 | `wc -l` | 2026-12-28 |

## Real-service checks

None. The trials call a real model, and they are the tests of the tasks.

## Decisions taken
Standing answer: on, 2026-12-28

| Id | Task | Question | Choice and reason | Other options |
|---|---|---|---|---|
| D1 | 2 | Is R6 written, when its problem does not show? | No, as AC6 says. With the old text, 4 of 4 builders added no test-only method, two of them for a shared instance with kept state that each test needs empty. AC4 stays as it is | Write the rule anyway, which costs every builder and reviewer a line for nothing |
| D2 | 2 | Is R7 written, when its problem does not show? | No, as AC6 says. With the old text, 2 of 2 reviewers already reported the useless test as `minor`. AC5 stays as it is | Write the line anyway, which changes nothing |
| D3 | 2 | Does a builder write a listed case that TEST-23 rules out? | Yes. The user approved the list, the reviewer asks for a test of every case in it, and plans approved before 1.6.0 can hold such cases. The brief needs no line for it: 2 of 2 builders wrote the listed cases without one | Skip the case with a reason, which the reviewer would report as a missing test |
| D4 | 2 | Does the small tier name `testing.md` for the test cases of its plan? | No. On the old text, 3 of 3 planners that read no reference listed the same cases as those that read it, and none tested a constant's value or the forwarding method | Name it, which costs every small plan about 2,200 more words to read |
| D5 | 1 | Does R1 hold in the trivial tier? | Yes, because G1 speaks of every test that craft writes. With the old text, 2 of 2 trivial runs left tests unproven. `SKILL.md` gets the short form | Make the trivial tier a non-goal |

## Tasks

### Task 1 — A failing test proves something  `[x]`
- Goal: the builder sees every test fail at its assertion.
- Spec: G1, R1, R2, R3, AC1, AC2, AC6
- Size: ~10 lines
- Files: modify `skills/build/briefs/builder.md`, `skills/build/SKILL.md` (step 2 of the trivial tier, D5), `skills/build/references/testing.md` (TEST-1), `skills/build/references/core.md` (the line of TEST-1)
- Design: step 1 of "The loop" asks for a failed assertion and for the empty function first. The rule about a test that passes at once asks for the proof, the undo and the rewrite.
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: trials with a headless Sonnet builder, old text against new. A task with one case that existing code already satisfies (AC1); a task that creates a module (AC2)
  - interactions: a test that passes against the empty version of a new module is proven too (R3 with R1)
- References: core.md, testing.md
- Complexity: normal. Depends on: none

### Task 2 — Tests and doubles worth writing  `[x]`
- Goal: useless tests are neither planned nor written, and doubles show the real data.
- Spec: G2, R4, R5, AC3, AC4, AC5, AC6
- Size: ~25 lines
- Files: modify `skills/build/references/testing.md` (TEST-23 and TEST-24, their exceptions and sources; TEST-11; the example of TEST-21), `skills/build/references/stacks/js-testing.md` (JST-16) and `python.md` (PY-26), which asked for exact messages, `skills/build/references/core.md`, `.claude-plugin/plugin.json` (1.6.0), `CHANGELOG.md`
- Design: TEST-23 goes under "Choosing cases", TEST-24 under "Scope and test doubles". Each one gets a line under "When not to apply".
- Pattern: none needed
- Test cases:
  - unit: none; the change is text
  - integration: trials with headless Sonnet, old text against new. A planner lists cases for a class with a constant and a forwarding method (AC3); a builder tests code that reads a typed record and a class with internal state (AC4); a reviewer judges a diff whose only fault is a useless test (AC5)
  - interactions: wording that the spec fixes keeps its test (R4 with its exception)
- References: core.md, testing.md
- Complexity: normal. Depends on: Task 1
