---
name: debug
description: Finds and proves the root cause of a non-trivial bug before fixing it. Use for failing or flaky tests, unexpected behavior, or performance regressions whose cause is not immediately obvious; reproduces, tests one hypothesis at a time, writes a regression test first, then fixes at the root.
---

# debug

Find the root cause, prove it, and only then fix it.

## Rules

- **Evidence before a fix.** Propose or write a fix only after step 6 has confirmed the root cause. A plausible story is not evidence.
- **One variable at a time.** Change one thing, observe, then keep it or revert it.
- **No symptom patch.** A retry, a null check, a longer timeout, or a swallowed error at the failure site is not a fix. Offer one only as a labelled stopgap when the user asks for one.
- **Three failed fixes, then stop.** A fix fails when the step 1 reproduction still fails or another test breaks. Revert it and return to step 4 with what it showed. Refuted hypotheses do not count, and the count runs for the whole bug. After the third failed fix, do not try a fourth: explain what each fix assumed and why it failed, and question the design with the user.

## Process

Work through every step in order. Before each step, write `Step N — <name>`. When a step needs no work, say why on that line and move on.

1. **Reproduce.** Make it fail on demand with one command. Record the command and exact output. For an intermittent failure, record the command and failure rate over N runs (enough to show at least five failures). If it cannot be reproduced, gather more data or ask the user; if still unreproducible, propose boundary logging so the next occurrence leaves evidence, note the bug stays open, and stop.
2. **Minimize.** Cut the input, steps, and code path down to the smallest case that fails the same way.
3. **Gather evidence.** Read the whole error and stack trace. Check recent changes. Compare with a working case.
4. **Rank hypotheses.** List candidate causes with evidence for and against each, ranked by evidence rather than ease of fix.
5. **Test one hypothesis.** State a falsifiable prediction, run the experiment, and log the result. Cross off refuted hypotheses and move to the next.
6. **Confirm the root cause.** Trace the wrong value or state back to where it is created. The cause explains every symptom, and toggling it toggles the failure. When unsure it is deep enough, use Root cause depth.
7. **Write a failing regression test.** Target the root cause at the lowest level that shows it. Run it and see it fail with the predicted error.
8. **Fix at the root.** Fix where the wrong value or state is created, not where it surfaces.
9. **Verify.** The regression test passes, the original reproduction passes, and no previously passing test fails. For intermittent failures, repeat all N runs with zero failures. Remove temporary instrumentation. If any check fails, the fix failed (see Rules).
10. **Look for sibling bugs.** Search for the same mistake elsewhere. Report what you find; fix siblings only when the user agrees.

Keep the hypothesis log in chat, one line per hypothesis:

```
H1: <cause> | predicts: <what would be seen> | experiment: <command or check> | result: confirmed | refuted | inconclusive
```

An inconclusive result needs a sharper experiment, not a guess.

## Pick a technique by symptom

The techniques live in [references/techniques.md](references/techniques.md). Read only the section you need.

| Symptom | Section |
|---|---|
| It worked before, or works elsewhere | Bisection over history; Working-versus-broken comparison |
| The failing input or steps are large | Delta debugging |
| Wrong data comes out of a multi-stage flow | Boundary instrumentation |
| It fails only sometimes | Flaky tests; Races |
| It is slow, or slower than before | Performance; Bisection over history |
| Memory keeps growing | Memory growth |
| A running service is failing | Running system |
| A high-level test fails and the cause is deep | Saff squeeze |
| A cause is found, but it may be a symptom | Root cause depth |
| No symptom fits, or you are stuck | Scientific method; Nine rules |

## Special cases

- **Running system.** Mitigation (rollback, feature flag, failover) may come before root cause after user confirmation, and is not the fix. Save logs and dumps before restarting, then continue at step 1. A code stopgap is not mitigation and still follows the no-symptom-patch rule.
- **No automated test can show it** (configuration, environment, infrastructure). Explain why, ask the user before proceeding, and record the manual reproduction before and after the fix.
- **Performance.** The regression test is a before-and-after benchmark or profile against a stated threshold.
- **Code to locate across many files.** Use `craft:scout`.

## Apply or hand over the fix

- **Active `craft:build` task.** Return the confirmed root cause, reproduction command, and regression test to that task instead of starting a new workflow.
- **Localized fix.** Execute steps 7 to 9 directly without loading `craft:build`, run the project's lint and type check, then finish with step 10 and the report.
- **Multi-component redesign.** When the root cause requires a substantial architectural change, load `craft:build` at step 7 and pass it the root cause, reproduction command, and regression test to write first; return here after step 9 for step 10 and the report.

## Harness actions

- **Ask the user.** Use `AskUserQuestion` (Claude Code) or `ask_question` (Antigravity); without one, give numbered options.

End with this report:

```
SYMPTOM: <what failed, and the command that reproduces it>
ROOT CAUSE: <path:line and what is wrong there>
EVIDENCE: <the observation or experiment that proves it>
FIX: <what changed, and where>
TEST: <the regression test, benchmark or manual reproduction, with its result before and after the fix>
SIBLINGS: <the same mistake elsewhere, or "none found">
```
