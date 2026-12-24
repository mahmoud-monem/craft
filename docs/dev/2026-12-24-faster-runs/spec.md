# Faster and more robust runs

Date: 2026-12-24. Branch: feat/faster-runs. Status: approved.

## Context

Nine sessions of craft on real product work (19 to 24 December 2026: five finished features, one in progress, 80 reviewed tasks) were measured from their transcripts. The longest run had 23 tasks.

- That run took 49 hours. For 14 of them the Mac was asleep while a subagent worked, and for 12 it waited for one answer. Of about 20 hours of agent work, 10 went to fix rounds and re-reviews.
- Over all runs, sleep during a dispatch cost at least 23 hours. Claude Code keeps the Mac awake with short processes of its own, and stops renewing them while subagents still work.
- The user picked the recommended option in 94 of 97 questions.
- Tasks of up to 300 added lines, tests included, passed their first review in 37 of 47 cases. Larger ones passed in 11 of 33. Without the longest run the numbers are 34 of 41 and 9 of 16.
- One task took 14 dispatches because its rule guessed what another program draws. It settled after the facts were measured and the rule was made simpler. A second task had the same cause.
- Reviewers mostly caught two changes in one request, the order of those changes, values already saved or never set, and a writer of the data that the plan had missed.
- In one run, checks against the real model ran between tasks and failed a task that the reviewer had approved without findings. In another, the check came after the pull request was opened. The pull request was merged four minutes later, and the check then found a defect.

## Goals and non-goals

G1 A run does not stop while the user is away, except for a decision that only the user may take.
G2 Tasks are small enough, and their plans complete enough, that more of them pass their first review.
G3 Behavior that depends on a real service, a real model or real rendering is checked before a pull request can be merged by mistake.
G4 Every run reports the numbers that show whether these changes work.

Non-goals:

- Running tasks at the same time, in one repository or in several.
- Lowering the cost of the main session.
- Token or cost numbers for Antigravity.
- Counting the planning phases in the run numbers.

## Business rules

### Planning

R1 Every task of a plan has an estimate of its added lines, code and tests together. Generated files, lock files, snapshots and data fixtures do not count. A task estimated above 300 lines is split before the gate. When a split would leave the test suite red, the task stays whole and the plan says why.

R2 When a rule or a design relies on behavior that the code under change does not state, craft measures that behavior before the gate of the plan. Examples are what another program draws, what a model or a service accepts, and what applies when nothing was saved. The plan records each fact with how and when it was measured. A fact that cannot be measured yet becomes a real-service check (R5), and the task that relies on it names that check.

R3 The test cases of every task cover interactions: two changes in one request, their order, a value already saved, a value never set, and the same request twice. The plan lists the ones that apply, or says that none applies and why.

R4 A task that stores or derives data lists every path that writes that data, found by a search of the code. Each path is covered by the task, or left out with a reason.

R5 The plan lists its real-service checks. Behavior that the automated tests cover only with a fake service, a fake model or no real rendering has one. Each check says what is done and what must come out, after which task it runs, what it needs (the name of a key, a login, a device), who runs it (craft or the user), and its result: open, passed or waived, with the date.

### Gate of phase 5

R6 Before the mode question, craft looks for every key that a check needs, by name, in the place where the project reads it. It never prints a value and never asks the user to paste one into the chat. The mode question names each missing key and the file it belongs in.

R7 The mode question also offers the standing answer: craft takes the option it recommends, logs it and goes on. It is offered in both modes and in both tiers, with the recommendation to turn it on. A session that resumes the plan asks again. When it is on, the plan records that and the date, so that a long session cannot forget it.

### Keeping the Mac awake

R8 On Claude Code on macOS, craft starts one keep-awake process at the start of phase 5. The process is tied to the session's own process and ends with it, or at the end of phase 6. A session never has two. The mode question tells the user to plug the Mac in and leave the lid open. When the process does not start, craft says so once and goes on. On Antigravity a test showed that such a process ends with the command that starts it, so craft starts nothing there, and the mode question asks the user to keep the Mac awake. On other systems craft does nothing. (Changed on 2026-12-24 in the planning phase, with the owner's approval.)

### During a task

R9 A builder that sees its task will pass 450 counted lines finishes the part that works on its own with the test suite green, commits it, and reports it as a part with what is left. Craft adds the rest to the plan as a new task directly after it, with the same number and the next letter (`Task 9b`). It then checks, reviews and ticks the first part. This needs no approval. In the small tier such a part does not count as a fourth task.

R10 A real-service check runs directly after the task it belongs to, before that task is ticked. A failed check starts a fix round and counts as one. When something the check needs is missing, the check stays open and the task is ticked.

R11 With the standing answer on, craft decides by its own recommendation:

- a decision that a builder asks for;
- a change to the plan;
- a rule of the spec that is missing or wrong, when an approved goal or acceptance criterion needs the change.

It still asks the user before it:

- adds, drops or changes a goal or a non-goal, or weakens an acceptance criterion;
- changes how money moves, or who may do or see what;
- touches live data, or does something that cannot be undone;
- pushes, or opens a pull request.

When it is not clear on which side a decision falls, craft asks.

R12 Every decision taken this way is one commit. The commit holds the change to the plan or the spec, and an entry in the plan: the question, the choice, the reason and the other options.

R13 After two failed fix rounds on a task, with the standing answer on, craft stops patching. It measures the facts behind the open findings, writes a simpler design for the task into the plan as a decision, and allows two more fix rounds. A task gets one such redesign. When the task still fails, craft stops and asks. With the standing answer off, craft stops and asks after two rounds, as before.

### Finish

R14 Craft runs every open check that it can run before it asks about the pull request. A failed check is a finding, and is fixed and reviewed like one.

R15 While a check is open, the pull request of every repository that the check covers is opened as a draft, and its description lists the open checks first. The question about the pull request says so. The user can waive a check in the answer, and the plan records the waiver.

R16 The approval of a draft pull request also covers marking it ready. When the last open check passes, craft writes the results into the description, marks the pull request ready and tells the user. When a check fails, craft fixes the branch and asks before it pushes.

R17 The final report lists every decision taken under the standing answer, every open or waived check, and the run numbers.

### Run numbers

R18 A run is identified by its plan file: the dispatches whose `PLAN` line names that file belong to it, in every session. The branch name in the transcripts is not used, because it can be wrong.

R19 In each session, the run lasts from its first dispatch to the end of its last one. Several sessions of one run add up.

R20 The numbers are:

- hours: the whole time, agents at work, asleep, waiting for the user, and the rest. Time asleep is not counted in any other number;
- cost by role: main session, first builds, fix rounds, first reviews, re-reviews, branch reviews, and other subagents;
- tasks: how many, how many passed their first review, and how many fix rounds they took;
- size: the median of the added lines per task, and how many tasks are above 300, counted as in R1.

R21 Cost uses list prices kept in the script with the date they were read. For a model without a price the script shows its tokens and says that its cost is missing.

R22 The script adds one line per run to a history file in the user's Claude configuration folder, and replaces the line when the same run is measured again. The line holds the repository's name, the plan's name, dates and numbers. It holds no code, no conversation text and no path.

R23 A number that cannot be determined is shown as unknown, never as zero. When no number can be determined, the script says why. The finish phase shows that reason and goes on.

R24 The script reads the transcripts, the sleep log of macOS and git. It changes nothing except the history file, and it sends nothing over the network.

## Acceptance criteria

AC1 A plan written for a rule that depends on what another program does holds the measured fact with its method and date. (R2)
AC2 In a plan written after the change, every task has a size estimate of at most 300 lines or a reason, its interaction cases, and its writers where it stores data. (R1, R3, R4)
AC3 A plan for behavior behind a real service lists a check with every field of R5.
AC4 The gate of phase 5 names a missing key and its file, offers the standing answer, and mentions power and lid on macOS. No transcript of the session holds the value of a key that exists. (R6, R7, R8)
AC5 After craft starts phase 5 in Claude Code on macOS, exactly one keep-awake process is tied to the session, also after a second start. It is gone when the session has ended. (R8)
AC6 A builder whose task passes 450 lines commits a working part. The plan then holds the new task, and the part is reviewed and ticked by itself. (R9)
AC7 With the standing answer on, a decision inside an approved goal raises no question, and leaves one commit with its entry in the plan. (R11, R12)
AC8 With the standing answer on, a decision that would add or drop a goal, or that changes how money moves, is asked. (R11)
AC9 With the standing answer on, a task with two failed fix rounds gets a simpler design in the plan before its next build. With it off, craft stops and asks. (R13)
AC10 A check with everything it needs runs before the tick of its task, and a failing one starts a fix round. (R10)
AC11 With one open check, the question in phase 6 says that the pull request opens as a draft and names the check. (R15)
AC12 On made-up transcripts with known content, the script prints exactly the expected numbers, for one session and for a run over two sessions. (R18 to R21)
AC13 On transcripts it cannot read, the script prints one line with the reason and returns an error status. (R23)
AC14 Two measurements of one run leave one line in the history file, and the lines of other runs unchanged. (R22)
AC15 The final report of phase 6 lists the decisions, the open and waived checks and the numbers, or the reason why there are no numbers. (R17, R23)
AC16 `uv run pytest -q` and `uv run python -m checker .` pass, and `claude plugin validate .` reports no error.

## Architecture

```
plan phase, small tier ──writes──> plan file <──reads, updates── execute phase ──> standing-answer rules
                                      ^                               │             (read only when on)
                                      │                               └──> builder, reviewer
                                 finish phase ──runs──> run report script
                                                          ├──> Claude Code transcripts (reads)
                                                          ├──> macOS sleep log, git    (reads)
                                                          └──> history file            (writes)
```

- **Rules live where their step happens.** The plan phase and the small tier hold R1 to R5, the execute phase R6 to R10, the finish phase R14 to R17. The rules for several repositories say which repositories get a draft.
- **The standing-answer rules (R11 to R13) are a file of their own.** A session reads it only when the user turns the option on, so other sessions do not pay for it.
- **The plan file holds the state.** Facts, checks with their results, decisions and the standing answer survive a new session and a compacted one.
- **The script depends on formats, not on phases.** It knows the dispatch block, the two report formats and the transcript records. No phase depends on its result.
- **The script ships inside the build skill's folder**, because the skill's files may link only to files in that folder.

## Contracts

### Sections of the plan

```
## Measured facts
| Fact | How it was measured | Date |

## Real-service checks
| Id | Do this, and expect this | After task | Needs | Who | Result |

## Decisions taken
Standing answer: on, <date>
| Id | Task | Question | Choice and reason | Other options |
```

A task gets the lines `Size: ~<n> lines` and, when it stores data, `Writers: <paths>`. Its test cases get the line `interactions: <cases, or "none", with the reason>`. The first two sections are always there, with "None" when they are empty. The third one appears when the standing answer is on.

### Builder report

A new status, `STATUS: partial`: a working part is committed. The report then has the line `REMAINING: <what is left of the task>`. The other statuses keep their meaning.

### Run report script

```
python3 <build skill folder>/scripts/run_report <plan file> [--no-history]
```

It needs Python 3.11 or later and no package. It prints the summary to standard output and returns 0. When no number can be determined, it prints `numbers not available: <reason>` to standard error and returns 1. A wrong call returns 2.

```
Run: <plan name> (<repository>), <first day> to <last day>
Time: 49.0 h in all; agents 20.0, asleep 14.4, waiting 12.8, other 1.8
Cost: $232 at list prices of <date>; main 72, builds 51, fixes 44, reviews 23, re-reviews 29, branch 13
Tasks: 23; 5 passed their first review; 32 fix rounds
Size: median 597 added lines; 17 tasks above 300
```

The numbers above only show the form.

### History file

`craft/runs.jsonl` in the Claude configuration folder (`CLAUDE_CONFIG_DIR` when it is set, otherwise `.claude` in the user's home). One JSON object per line. The repository's name and the plan's name together identify a run.

## Error handling

| Failure | Where it is handled | What the user sees |
|---|---|---|
| Transcripts missing or in an unknown format | Script | `numbers not available`, with the reason, in the final report |
| Python missing or too old | Finish phase | The same, with that reason |
| No sleep log, or one that starts after the run did | Script | Time asleep is unknown, and the other times say that they may include sleep |
| The commits of a task no longer exist | Script | That task is left out of the size numbers, and the summary says how many are missing |
| The history file cannot be written | Script | The summary, then one line with the reason |
| The keep-awake process does not start | Execute phase | One sentence; the run goes on |
| A key is missing | Execute and finish phase | It is named at the gate; the check stays open; the pull request is a draft |
| The repository has no draft pull requests | Finish phase | The title starts with `WIP`, as rule GIT-17 says |

## Test strategy

- **Script, unit:** records with missing fields, overlapping and nested times, sleep that crosses a boundary, prices of known and unknown models, verdicts, counted and uncounted files, and the history file.
- **Script, integration:** made-up transcripts on disk with a real git repository, run through the command line.
- **Script, by hand:** its output for the longest measured run is compared with the numbers under Context. A difference is explained in the plan. This uses private transcripts, so it is not an automated test.
- **Skill text:** headless trial sessions in scratch repositories, before and after the change. The pull-request step is tried up to its question, because the scratch remotes are not on GitHub.
- **Not automated:** a whole night with an idle Mac, and whether real runs become faster. The next real runs show both.

## Open questions

None.
