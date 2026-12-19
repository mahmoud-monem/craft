---
name: debug
description: Finds the root cause of a bug before fixing it. Use for a bug, failing test, unexpected behavior, flaky test or performance regression. Reproduces, gathers evidence, tests one hypothesis at a time, writes a regression test first, then fixes at the root.
---

# debug

Find the root cause, prove it, and only then fix it.

## Rules

- **Evidence before a fix.** Propose or write a fix only after step 6 has confirmed the root cause. A plausible story is not evidence.
- **One variable at a time.** Change one thing, observe, then keep it or revert it.
- **No symptom patch.** A retry, a null check, a longer timeout or a swallowed error at the place where the failure shows is not a fix. Offer one only as a labelled stopgap, and only when the user asks for one.
- **Three failed fixes, then stop.** A fix fails when the step 1 reproduction still fails after it, or when another test breaks. Revert it and go back to step 4 with what it showed. Refuted hypotheses do not count, and the count runs for the whole bug. After the third failed fix, do not try a fourth: tell the user what each fix assumed and why it failed, and question the design with them.

## Process

Work through every step in order. Before each step, write a line `Step N — <name>`. When a step needs no work (the case is already minimal, for example), say why on that line and move on.

1. **Reproduce.** Make it fail on demand with one command. Record the command and the exact output. For an intermittent failure, record the command and its failure rate over N runs instead, with N large enough to show at least five failures. When it cannot be reproduced, collect more data (logs, inputs, environment) or ask the user; do not guess. If it still cannot be reproduced, propose logging at the suspected boundaries so the next occurrence leaves evidence, tell the user the bug stays open, and stop.
2. **Minimize.** Cut the input, the steps and the code path down to the smallest case that still fails the same way.
3. **Gather evidence.** Read the whole error and stack trace. Check what changed last. Compare with a case that works.
4. **Rank hypotheses.** List the candidate causes with the evidence for and against each. Rank them by evidence, not by how easy the fix would be.
5. **Test one hypothesis.** State a prediction that could prove it wrong, run the experiment, and log the result. A refuted hypothesis is a result: cross it off and take the next.
6. **Confirm the root cause.** Trace the wrong value or state back to where it is created. The cause explains every symptom, and turning it on and off turns the failure on and off. When unsure that the cause is deep enough, use Root cause depth.
7. **Write a failing regression test.** It targets the root cause at the lowest level that shows it. Run it and see it fail with the error the root cause predicts.
8. **Fix at the root.** Fix where the wrong value or state is created, not where it surfaces.
9. **Verify.** The regression test passes, the original reproduction passes, and no test that passed before the fix now fails. For an intermittent failure, repeat the same N runs; none may fail. Remove temporary instrumentation. If any check fails, the fix failed: see the rules.
10. **Look for sibling bugs.** Search for the same mistake elsewhere. Report what you find; fix it only when the user agrees.

Keep the log in chat as you go, one line per hypothesis:

```
H1: <cause> | predicts: <what would be seen> | experiment: <command or check> | result: confirmed | refuted | inconclusive
```

An inconclusive result needs a sharper experiment, not a guess.

## Pick a technique by symptom

The techniques are in [references/techniques.md](references/techniques.md). Use them at any step, and read only the section you need.

| Symptom | Section |
|---|---|
| It worked before, or works elsewhere | Bisection over history; Working-versus-broken comparison |
| The failing input or the steps are large | Delta debugging |
| Wrong data comes out of a flow with several stages | Boundary instrumentation |
| It fails only sometimes (a test or the program) | Flaky tests; Races |
| It is slow, or slower than before | Performance; Bisection over history when it was fast at a known commit |
| Memory keeps growing | Memory growth |
| A running service is failing | Running system |
| A high-level test fails and the cause is deep | Saff squeeze |
| A cause is found, but it may be a symptom | Root cause depth |
| No symptom fits, or you are stuck | Scientific method; Nine rules |

## Special cases

- **Running system.** Mitigation (rollback, feature flag, failover) may come before the root cause, and it is not the fix. Propose it to the user and act only after they confirm. Save logs and dumps before any restart, then continue at step 1. A code stopgap is not mitigation and still follows the no-symptom-patch rule.
- **No automated test can show it** (configuration, environment, infrastructure). Say why, and ask the user before taking this path. Record the exact manual reproduction and its result before and after the fix.
- **Performance.** The regression test is a measurement: the same benchmark or profile before and after, against a stated threshold.
- **Code to locate across many files.** Use the scout skill.

## Hand over the fix

At step 7, load the build skill and give it the root cause, the reproduction command and the regression test to write first. The build skill proposes the tier, trivial or small. When a running build task sent the bug here, give the root cause back to that task instead of starting a new one. After step 9, return here for step 10 and the report.

End with this report:

```
SYMPTOM: <what failed, and the command that reproduces it>
ROOT CAUSE: <path:line and what is wrong there>
EVIDENCE: <the observation or experiment that proves it>
FIX: <what changed, and where>
TEST: <the regression test, benchmark or manual reproduction, with its result before and after the fix>
SIBLINGS: <the same mistake elsewhere, or "none found">
```
