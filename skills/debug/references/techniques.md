# Debugging techniques

Each section gives when to use the technique, its steps, its limits and its source. A statement followed by "(practice)" is common practice, or a fact, that the cited source does not state.

## Scientific method

**Use when:** the cause is unknown and the next step would be a guess.

1. Ask one question about the failure.
2. State a hypothesis that answers it.
3. Derive a prediction that would prove the hypothesis wrong if it does not come true.
4. Run an experiment that tests the prediction.
5. Repeat steps 2 to 4 until the hypothesis agrees with every observation.
6. Log each experiment: input, expectation, output, outcome. Number the hypotheses.

**Limits:** the source names the usual ways to go wrong: fixing without understanding, keeping everything in your head, scattering print statements, and changing code at random until the failure goes away.

**Source:** Zeller, [Introduction to Debugging](https://www.debuggingbook.org/html/Intro_Debugging.html), The Debugging Book.

## Nine rules

**Use when:** you are stuck and want a checklist for the whole hunt.

1. Understand the system: know how it is supposed to work.
2. Make it fail: reproduce it on demand.
3. Quit thinking and look: observe the real failure.
4. Divide and conquer: split the search space, keep the half with the fault.
5. Change one thing at a time.
6. Keep an audit trail: write down what you did and what happened.
7. Check the plug: verify the basic assumptions.
8. Get a fresh view.
9. If you didn't fix it, it ain't fixed: remove the fix and see it break, restore the fix and see it work.

**Limits:** a checklist, not a method for one kind of bug.

**Source:** Agans, *Debugging: The 9 Indispensable Rules*, as summarized in [Debugging: 9 Indispensable Rules](https://embeddedartistry.com/blog/2017/9/6/debugging-9-indispensable-rules) (a secondary summary of the book).

## Bisection over history

**Use when:** it worked at a known commit and fails at a later one.

1. Start: `git bisect start`, then `git bisect bad` on the failing commit and `git bisect good <rev>` on the working one.
2. Test each commit that git checks out and mark it `git bisect good` or `git bisect bad`.
3. Or automate: `git bisect run <command>`. Exit code 0 means good. Codes 1 to 127, except 125, mean bad. Code 125 means the commit cannot be tested and is skipped. Any other code aborts the bisection.
4. Mark a commit that cannot be tested with `git bisect skip`.
5. When "good" and "bad" do not fit the question, use `git bisect start --term-old <term> --term-new <term>`, or the terms `old` and `new`.
6. Finish with `git bisect reset`.

**Limits:** when a skipped commit is next to the first bad one, git cannot name a single culprit. The terms `good`/`bad` and `old`/`new` cannot be mixed in one bisection. The test command must be reliable: a flaky test sends the search the wrong way (practice). Keep the test script outside the work tree, or untracked, so that every checkout runs the same test (practice).

**Source:** [git-bisect](https://git-scm.com/docs/git-bisect), Git documentation.

## Delta debugging

**Use when:** a large input, a long list of steps or a large set of changes fails, and only part of it matters.

1. Confirm that the whole input fails.
2. Split the input into n chunks, starting with n = 2.
3. Remove one chunk at a time and test what remains.
4. When what remains still fails, keep it as the new input and set n to max(n − 1, 2).
5. When no removal still fails, double n, up to one element per chunk.
6. Stop when no single element can be removed. The result is 1-minimal: removing any one element makes the failure disappear.

**Limits:** the test must be deterministic, and "fails" must mean the same failure, not any failure. The result is 1-minimal, not the smallest possible input. The number of tests ranges from logarithmic to quadratic in the input size. The same idea isolates the failure-inducing change in a large set of code changes.

**Source:** Zeller, [The Delta Debugger](https://www.debuggingbook.org/html/DeltaDebugger.html), The Debugging Book; [Delta Debugging](https://www.st.cs.uni-saarland.de/dd/), Saarland University.

## Working-versus-broken comparison

**Use when:** one case works and a similar case fails: another machine, another input, another version.

1. Capture the same information from the working run and the failing run.
2. Compare the two, and list what happens only in the failing run. List version, configuration, environment, input data and dependencies first (practice).
3. Start with what touched the system last: the most recent changes.
4. Make the working case fail, or the failing case work, by changing one difference at a time.

**Limits:** two runs differ in many irrelevant ways. A difference is a hypothesis until changing it alone flips the result.

**Source:** Agans' rules, as summarized in [Debugging: 9 Indispensable Rules](https://embeddedartistry.com/blog/2017/9/6/debugging-9-indispensable-rules); Google SRE Book, [Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/).

## Boundary instrumentation

**Use when:** a flow with several stages produces a wrong result and the faulty stage is unknown.

1. List the stages and the boundaries between them.
2. Pick the search order. Walk from one end to the other when the flow is short. Split it in half when it is long.
3. At the chosen boundary, look at the data that crosses it: log it, or assert what it must be (practice).
4. Keep the part where the data first goes wrong, and repeat inside it.
5. Stop at the one stage whose input is right and whose output is wrong. Remove the instrumentation afterwards (practice).

**Limits:** the source describes the two search orders, not a logging recipe. Instrumentation changes timing, so use it with care on timing-dependent failures (practice).

**Source:** Google SRE Book, [Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/).

## Flaky tests

**Use when:** a test passes and fails on the same code.

1. Run the test many times to measure how often it fails (practice).
2. Run the suite in random order. A failure that depends on the order points to state shared between tests.
3. Run the suite in parallel. A failure that appears only then points to a dependence on another test's side effects.
4. Run the test alone. Failing alone points inside the test or the code. Failing only in the suite points to another test (practice).
5. Match the cause to a category: system state the test does not control or global state shared between tests, an assertion that is too strict (floating point, timing), or work on another thread that the test does not wait for.
6. Fix the cause instead of adding a rerun or a sleep (practice).

**Limits:** rerunning a test or marking it as an expected failure hides the problem. The source calls permanent quarantine dangerous.

**Source:** [Flaky tests](https://docs.pytest.org/en/stable/explanation/flaky.html), pytest documentation.

## Races

**Use when:** a failure is intermittent or depends on timing, and threads or processes share state.

1. Native code: build with `-fsanitize=thread -g -O1` and run. A `WARNING: ThreadSanitizer: data race` report shows both conflicting accesses and where each thread was created. Go: `go test -race` runs the same kind of detector (practice).
2. Record the failure with `rr record --chaos <program>`. Chaos mode makes an intermittent failure show up more often.
3. Replay with `rr replay`. The replay is the same every time, so set a watchpoint on the corrupted value and run backwards with `reverse-cont` to the write that corrupted it.
4. Without these tools, repeat the test many times under load to raise the failure rate (practice).

**Limits:** ThreadSanitizer slows a program 5 to 15 times and uses 5 to 10 times the memory. All code must be built with it, or it reports false races and misses real ones. rr runs on Linux only and runs the threads on a single core.

**Source:** [ThreadSanitizer](https://clang.llvm.org/docs/ThreadSanitizer.html), Clang documentation; [rr](https://rr-project.org/).

## Performance

**Use when:** it is slow, or slower than before, and the bottleneck is unknown.

1. Measure before changing anything, with a benchmark you can repeat (practice).
2. Apply the USE method: for every resource (CPU, memory, disk, network), check utilization, saturation and errors. Check errors first, because they are the quickest to interpret. For a slow function or test inside one process, go straight to step 4 (practice).
3. Follow up each finding with a closer tool.
4. For CPU time, sample stacks with a profiler and draw a flame graph. The x-axis is the sorted stack population, not time. The y-axis is stack depth. A frame's width is the time spent in it and in everything it calls. Wide frames with nothing above them, the plateaus at the top, are where the CPU time was spent.
5. Change only what the evidence points to, then measure again with the same benchmark (practice).

**Limits:** utilization is the average time a resource was busy, so a long average hides short bursts. Saturation is queued work. Avoid the two anti-methods the source names: the streetlight method (looking only where your familiar tools point) and random change (changing settings at a guess to see whether the number improves). A flame graph shows no order of events.

**Source:** Gregg, [The USE Method](https://www.brendangregg.com/usemethod.html), [Performance Analysis Methodology](https://www.brendangregg.com/methodology.html) and [Flame Graphs](https://www.brendangregg.com/flamegraphs.html).

## Memory growth

**Use when:** memory climbs when an action is repeated.

1. Let the process start up and warm up, then take a heap snapshot.
2. Run the suspected action several times, then take a second snapshot.
3. Compare the two. Look for object types whose count or size only grows.
4. For a growing type, follow its retainers to find what keeps it alive.
5. Python: call `tracemalloc.start()` early, take two snapshots with `tracemalloc.take_snapshot()`, and compare them with `snapshot2.compare_to(snapshot1, 'lineno')`.
6. Native code: build with `-fsanitize=address`, which includes leak detection on Linux, or run under Valgrind with `--leak-check=yes`.

**Limits:** taking a heap snapshot in Node.js blocks the main thread and can double memory use for a moment. `tracemalloc` does not see memory allocated before it was started. Valgrind slows a program 20 to 30 times; AddressSanitizer about 2 times. Leak checkers report memory that nothing points to at exit. Memory that is still referenced, such as a cache that only grows, is not a leak to them, so use snapshots for it (practice).

**Source:** [Record heap snapshots](https://developer.chrome.com/docs/devtools/memory-problems/heap-snapshots), Chrome DevTools; [Using Heap Snapshot](https://nodejs.org/en/learn/diagnostics/memory/using-heap-snapshot), Node.js; [tracemalloc](https://docs.python.org/3/library/tracemalloc.html), Python documentation; [AddressSanitizer](https://clang.llvm.org/docs/AddressSanitizer.html), Clang; [Valgrind Quick Start](https://valgrind.org/docs/manual/quick-start.html).

## Running system

**Use when:** a live service misbehaves.

1. Write the problem report: expected behavior, actual behavior, how to reproduce.
2. Triage: stop the damage first, and preserve evidence such as logs. As an agent, propose the mitigation and act only after the user confirms (practice).
3. Examine: read the metrics, the logs and the traces of each component.
4. Diagnose: simplify and reduce, ask what the system is doing, where and why, and check what touched it last.
5. Test and treat: design tests whose outcomes rule hypotheses in or out, and take notes on what was tried.
6. Cure: confirm the cause, fix it, and write up what happened.

**Limits:** the source warns against chasing symptoms that are not related, against preferring an unlikely theory to a likely one, and against reading a correlation as a cause. A negative result is still a result and worth recording.

**Source:** Google SRE Book, [Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/).

## Saff squeeze

**Use when:** a high-level test fails and the defect is buried several calls deep. It also yields the regression test.

1. Copy the failing high-level test.
2. Inline into the copy the method under test that misbehaves.
3. Move the failing assertion as early as it still fails.
4. Delete the parts of the test that no longer matter.
5. Repeat until the test is the smallest one that shows the defect.

**Limits:** keep a way back to the code before the squeeze. When the squeezed test passes, the defect was lost in the last step: go back one step.

**Source:** Beck, [The Saff Squeeze](https://newsletter.kentbeck.com/p/the-saff-squeeze).

## Root cause depth

**Use when:** a cause is found and the question is whether it is deep enough to fix.

1. State the problem.
2. Ask why it happened, and write a specific answer.
3. Take the answer as the new problem and ask again.
4. Stop at a cause someone can act on. Five rounds is a guideline, not a rule.
5. Separate the trigger (what set the failure off this time) from the root cause (the defect that made it possible).

**Limits:** the method tends to stop at a symptom, depends on who asks, and follows a single chain when a failure has several causes.

**Source:** [Five whys](https://en.wikipedia.org/wiki/Five_whys), Wikipedia (secondary); Google SRE Book, [Example Postmortem](https://sre.google/sre-book/example-postmortem/).
