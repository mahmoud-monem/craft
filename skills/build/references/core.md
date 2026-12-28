# Core rules

Every builder and reviewer reads this page first, in every tier. Each line is the short form of a rule, and the ID in brackets names the full rule. The prefix names its file in this folder: CC `clean-code.md`, OOP `solid-oop.md`, ARCH `clean-architecture.md`, PAT `design-patterns.md`, PRAG `pragmatic-engineering.md`, TEST `testing.md`, BE `backend.md`, REST `rest-api.md`, GIT `git-github.md`. Open a file only when the task names it or a finding needs the full rule. Where the project's rule files or its established code differ from a rule, the project wins.

## Scope and size

- Build only what the task requires: no feature, flag, parameter, hook or extension point "for later". (PRAG-1, PRAG-4)
- Keep the diff inside the task: every hunk traces to the requirement. No unrelated refactor, rename, reformat or upgrade. (PRAG-18)
- Pick the smallest construct that does the job: a function before a class, a module before a service. (PRAG-3)
- Add no interface that has one implementation and no test fake, no layer that only forwards calls, and no setting with one value. (PRAG-5, PRAG-7, PRAG-6)
- Name the present problem before you use a pattern. "None needed" is a valid answer, and a plain language feature comes first. (PAT-1, PAT-2)
- Remove duplicated knowledge, not look-alike code, and extract shared code at the third occurrence. (PRAG-9, PRAG-10)
- Write the clear version first, and optimize only a bottleneck you have measured. (PRAG-15)

## Names and functions

- Name a variable for its role in the domain and a function with a verb phrase, use one word per concept, and put every side effect in the name. (CC-1, CC-2, CC-3, CC-5)
- Give a function one purpose at one level of abstraction, with guard clauses first and the main path at the lowest indent. (CC-6, CC-7)
- Take at most three parameters, and pass no boolean that selects what the function does. (CC-8, CC-9)
- A function either changes state or returns data, and changes no argument or shared state that its name does not announce. (CC-11, CC-10)
- Comment only what the code cannot say: why, a warning, or a link to a spec or ticket. Replace a magic value with a named constant. (CC-12, CC-24)
- Delete dead code, unused parameters and commented-out code. (CC-25)

## Errors

- Never swallow an error: no empty `catch` or `except`, and no log-and-continue as if the call succeeded, unless a comment says why that is safe. (CC-19)
- Catch only the exception types you can handle, around the fewest lines that can raise them. (CC-20)
- Fail fast where a value enters, and never replace a missing or invalid value with a silent default. (CC-21)
- Signal failure with an exception or the project's typed result, never with a sentinel or `null`. (CC-17, CC-18)
- Say what failed and with which identifying values, and keep the original error as the cause. (CC-22, CC-23)

## Objects and layers

- Give a class one reason to change, and keep its fields private behind operations. (OOP-1, OOP-7)
- Pass IO collaborators in through the constructor; business logic never constructs them. Type them with an interface only when a second implementation or a test fake exists. (OOP-5)
- Reuse by composition, and inherit only for a true subtype that keeps the base contract. (OOP-6, OOP-3)
- Replace a type switch that repeats across functions with one class per variant. A single switch stays. (OOP-14)
- Point dependencies inward: domain and use-case code imports no framework, ORM or vendor SDK. (ARCH-1, ARCH-2)
- Keep adapters to converting data: a controller maps input and calls one use case and holds no business decision; a repository translates and may hold a named query. (ARCH-6)
- Validate shape at the edge and business rules in the core. Raise domain errors, and translate them in the adapter. (ARCH-11, ARCH-13)
- Wire the concrete classes in one composition root, and pass configuration values in from there. (ARCH-14, ARCH-15)
- Add a layer, port or mapping only for a present need: business rules worth testing without IO, a second driver, or a second data source. (ARCH-18)

## Tests

- Write the test first, run it, and see it fail the way you predicted, not on a missing name or import. Then write the least code that passes, and refactor only on green. (TEST-1, TEST-2)
- Start a bug fix with a test that reproduces the bug. (TEST-6)
- Enumerate the cases: happy path, both sides of each boundary, empty and null input, invalid input, each error path, each state transition. (TEST-4, TEST-5)
- Write no test for code that only forwards a call (an adapter around an external service keeps its integration test), for what the framework or a library does, or for a constant's value or wording, unless the spec or a contract fixes it. (TEST-23)
- Test through the public interface, one behavior per test, and assert the exact outcome. (TEST-13, TEST-8, TEST-11)
- Use the real dependency when it is fast and deterministic, otherwise a fake. Do not mock a type you do not own, and give a double every field of the real data. (TEST-14, TEST-16, TEST-24)
- Keep tests deterministic and independent: in unit tests no real clock, unseeded randomness or network; no fixed sleep anywhere; any order passes. (TEST-17, TEST-18, TEST-19)
- Never weaken a test to make it pass, and do not assert what you told a double to do. (TEST-20, TEST-21)

## Services

- Validate every external input at the boundary, and pass SQL values as bound parameters. (BE-3, BE-4)
- Keep secrets out of source, config files and logs, and personal data out of logs. (BE-2, BE-16)
- Set a timeout on every remote call. Run one use case in one transaction, with no remote call inside it. (BE-11, BE-6, BE-7)
- In an HTTP API, choose the method by its semantics, return the exact status code, and never return 200 with an error in the body. (REST-4, REST-5, REST-9)

## Commits

- Commit one logical change together with its tests, under the repository's message convention, otherwise Conventional Commits. (GIT-2, GIT-4, GIT-9, GIT-5)
- Never commit secrets or generated files, and never rewrite shared history. (GIT-11, GIT-12, GIT-10)

## LLM failure modes

These rules are defined here. They name mistakes typical of code written by a language model.

- **LLM-1** Call only what exists. Before you use a function, option, import, flag or config key, find it in the project's code, in the installed version of the dependency, or in its documentation. Never write an API from memory of how it should look.
- **LLM-2** Return no fake success in the code you hand over. No hard-coded result, stub body, placeholder or `TODO` where the task asks for behavior, and no branch that recognizes a test's input.
- **LLM-3** Claim only what you ran. Say that a test passes or a bug is fixed only after you ran the command in this session and read its output. Name what you did not run.
- **LLM-4** Guard only against what can happen. Check an argument where it enters (CC-21), not again in each private helper; an entity or value object still enforces its own invariants (OOP-7, OOP-12). No `try` around code that cannot raise, and no fallback that nobody asked for.
- **LLM-5** Copy the neighbors. Read one similar file first, and follow its naming, structure, error handling and test style. Reuse an existing helper or library before you add one.
- **LLM-6** Leave the rest alone. Do not delete, rewrite or "improve" code, comments or tests that the task does not touch, and do not change a public name or signature unless the task says so.
- **LLM-7** Finish the change. Update every caller of what you renamed or changed, and leave no debug output, unused import, abandoned attempt or stray file.
- **LLM-8** Comment the code, not the change. No change narration in a comment or a name (`// added retry`, `// fixed as requested`, `parseOrderNew`); that belongs in the commit message. Domain words such as `fixedFee` or `newPassword` are fine.
- **LLM-9** Stop when the task does not fit the code. When the task names something the code lacks, or two requirements conflict, stop and report it. A change that does less than the task asks, without saying so, is a finding.
