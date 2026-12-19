---
name: scout
description: Dispatches read-only investigators to locate code or trace a flow across many files. Use when the location is unknown or the search is broad; not for a question one file answers. Picks the model by question difficulty and returns file and line facts with a short conclusion.
---

# scout

Find or trace code with read-only investigators, so the search stays out of the main context.

## 1. Search inline or dispatch

Search inline, with no scout, when the file or symbol is named, or when one search for a named string will answer.

Dispatch a scout when any of these holds:

- the location is unknown;
- the sweep is broad: every use, every caller, a whole folder to map;
- the answer needs a flow followed across several files.

## 2. Pick the model tier by the question

| Tier | Question | Example |
|---|---|---|
| fast | Locate, list or map | "Where is the retry limit set, and what reads it?" |
| balanced | Trace a flow or explain behavior across modules | "How does a request get from the controller to the queue?" |
| strongest | Find a root cause or judge the architecture | "Why do two workers sometimes process the same job?" |

Pick the lowest tier that fits the question.

## 3. Write the dispatch

Dispatch a subagent in the scout role, at the model tier picked in section 2, with exactly this block. Paste nothing from files into it.

```
Read the BRIEF file first and follow it. If you cannot read it, reply `NO BRIEF: <reason>` and stop.
ROLE: scout
BRIEF: <absolute path of brief.md, the file next to this SKILL.md>
GOAL: <one sentence: what the answer is needed for>
KNOWN: <facts already established and places already ruled out, or "nothing">
SCOPE: <folders or files to search, and any to skip>
QUESTIONS:
1. <one answerable question>
```

- The brief is [brief.md](brief.md). Pass its path; the scout reads it first.
- One scout takes at most three questions, all about the same area and of the same tier. Other questions go to separate scouts.
- KNOWN holds facts, not guesses. A guess goes into QUESTIONS as something to test, because a scout handed a conclusion tends to confirm it.
- Ask for a fix proposal only when the user asked for one, and ask it as a question.

## 4. Fan out

- Independent scouts go out together in one batch.
- At most three scouts run at a time, unless the user asks for more. The rest go out as scouts return.
- A question that needs another question's answer waits for it.

## 5. Use the report

A scout returns rows of `path:line — fact`, then `CONCLUSION:` of at most five lines.

- A row marked `(unverified)` is a lead, not a fact. Read the line yourself before relying on it.
- Open a cited file only when the next step needs it.
- Tell the user the conclusion and only the rows that matter to their question.
- When prose replaces the rows or a question is left unanswered, dispatch once more, one tier higher if there is one, and name what is missing. A lead-in line or a line range is not a reason. After a second failure, search inline and tell the user.
- A reply `NO BRIEF` means the scout could not read the plugin's files. Search inline, and tell the user that the permission settings block reads of the plugin folder (the README gives the rule that allows them).
