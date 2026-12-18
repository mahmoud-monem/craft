---
name: scout
description: Dispatches read-only investigators to locate code or trace a flow across many files. Use when the location is unknown or the search is broad; not for a question one file answers. Picks the model by question difficulty and returns file and line facts with a short conclusion.
---

# scout

Find or trace code with read-only investigators, so the search stays out of the main context.

## 1. Search inline or dispatch

Search inline, with no scout, when the file or symbol is already named or one search will answer.

Dispatch a scout when any of these holds:

- the location is unknown and a first search did not find it;
- the sweep is broad: every use, every caller, a whole folder to map;
- the answer needs a flow followed across several files.

## 2. Pick the model tier by the question

| Tier | Question | Example |
|---|---|---|
| fast | Locate, list or map | "Where is the retry limit set, and what reads it?" |
| balanced | Trace a flow or explain behavior across modules | "How does a request get from the controller to the queue?" |
| strongest | Find a root cause or judge the architecture | "Why do two workers sometimes process the same job?" |

Pick the lowest tier that fits the question. The size of the repository does not raise the tier.

## 3. Write the dispatch

Dispatch a subagent in the scout role with exactly this block. Paste nothing from files into it.

```
ROLE: scout
BRIEF: <absolute path of brief.md in this skill's folder>
GOAL: <one sentence: what the answer is needed for>
KNOWN: <facts already established and places already ruled out, or "nothing">
SCOPE: <folders or files to search, and any to skip>
QUESTIONS:
1. <one answerable question>
```

- The brief is [brief.md](brief.md). Pass its path; the scout reads it first.
- One scout takes at most three questions, and only questions about the same area.
- KNOWN holds facts, not guesses. A guess goes into QUESTIONS as something to test, because a scout handed a conclusion tends to confirm it.
- Ask for a fix proposal only when the user asked for one, and ask it as a question.

## 4. Fan out

- Independent questions go out together in one batch, one scout each.
- At most three scouts at a time, unless the user asks for more.
- A question that needs another question's answer waits for it.

## 5. Use the report

A scout returns rows of `path:line — fact`, then `CONCLUSION:` of at most five lines.

- A row marked `(unverified)` is a lead, not a fact. Read the line yourself before relying on it.
- Open a cited file only when the next step needs it.
- Tell the user the conclusion and only the rows that matter to their question.
- When the report has another shape or leaves a question unanswered, dispatch once more and name what is missing. After a second failure, search inline and tell the user.
- Raise the tier by one and dispatch again only when the conclusion rests on unverified rows.
