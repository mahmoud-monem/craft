---
name: debug
description: Finds the root cause of a bug before fixing it. Use for a bug, failing test, unexpected behavior, flaky test or performance regression. Reproduces, gathers evidence, tests one hypothesis at a time, writes a regression test first, then fixes at the root.
---

# debug

Find the root cause, prove it, and only then fix it.

## Rules

- **Evidence before a fix.** Propose or write a fix only after an observation or an experiment supports one root cause. A plausible story is not evidence.
- **One variable at a time.** Change one thing, observe, then keep it or revert it.
- **No symptom patch.** A retry, a null check, a longer timeout or a swallowed error at the place where the failure shows is not a fix. Offer one only as a labelled stopgap, and only when the user asks for one.
- **Three failed fixes, then stop.** When three fixes have not removed the failure, do not try a fourth. Tell the user what each fix assumed and why it failed, and question the design with them.

## Process

Work through the steps in order. Say which step you are on.

1. **Reproduce.** Make it fail on demand with one command. Record the command and the exact output. When it cannot be reproduced, collect more data (logs, inputs, environment) or ask the user; do not guess.
2. **Minimize.** Cut the input, the steps and the code path down to the smallest case that still fails the same way.
3. **Gather evidence.** Read the whole error and stack trace. Check what changed last. Compare with a case that works. Use the technique for the symptom from the index below.
4. **Rank hypotheses.** List the candidate causes with the evidence for and against each. Rank them by evidence, not by how easy the fix would be.
5. **Test one hypothesis.** State a prediction that could prove it wrong, run the experiment, and log the result. A refuted hypothesis is a result: cross it off and take the next.
6. **Confirm the root cause.** It explains every symptom, and turning it on and off turns the failure on and off.
7. **Write a failing regression test.** It fails because of the root cause, at the lowest level that shows it.
8. **Fix at the root.** Fix where the wrong value or state is created, not where it surfaces.
9. **Verify.** The regression test passes, the original reproduction passes, and the full test suite passes. Remove temporary instrumentation.
10. **Look for sibling bugs.** Search for the same mistake elsewhere. Report what you find; fix it only when the user agrees.

Keep the log as you go, one line per hypothesis:

```
H1: <cause> | predicts: <what would be seen> | experiment: <command or check> | result: confirmed | refuted
```

## Pick a technique by symptom

The techniques are in [references/techniques.md](references/techniques.md). Read only the section you need.

| Symptom | Section |
|---|---|
| It worked before, or works elsewhere | Bisection over history; Working-versus-broken comparison |
| The failing input or the steps are large | Delta debugging |
| Wrong data comes out of a flow with several stages | Boundary instrumentation |
| A test fails only sometimes | Flaky tests; Races |
| It is slow, or slower than before | Performance |
| Memory keeps growing | Memory growth |
| A running service is failing | Running system |
| A high-level test fails and the cause is deep | Saff squeeze |
| No symptom fits, or you are stuck | Scientific method; Nine rules |

## Special cases

- **Running service.** Limit the damage first, and keep the evidence (logs, dumps) before restarting anything.
- **No automated test can show it** (configuration, environment, infrastructure). Say why, and record the exact manual reproduction and its result before and after the fix.
- **Performance.** The regression test is a measurement: the same benchmark or profile before and after, against a stated threshold.
- **Code to locate across many files.** Use the scout skill.

## Hand over the fix

Steps 7 to 9 run as a task of the build skill, in the trivial or small tier, with the regression test written first.

End with this report:

```
SYMPTOM: <what failed, and the command that reproduces it>
ROOT CAUSE: <path:line and what is wrong there>
EVIDENCE: <the observation or experiment that proves it>
FIX: <what changed, and where>
TEST: <the regression test, and that it failed before the fix and passes after it>
SIBLINGS: <the same mistake elsewhere, or "none found">
```
