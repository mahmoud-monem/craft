---
name: scout
description: Dispatches read-only investigators to locate code or trace a flow across many files. Use when the location is unknown or the search is broad across modules; search inline when one file or named symbol answers the question.
---

# scout

Find or trace code with read-only investigators so broad searches stay out of the main context.

## 1. Search inline or dispatch

Search inline, with no scout, when the file or symbol is named, or when one search for a named string will answer.

Dispatch a scout when any of these holds:

- the location is unknown;
- the sweep is broad: every use, every caller, or a whole folder to map;
- the answer needs a flow traced across several files.

## 2. Pick model and effort automatically

Run `printenv CLAUDE_CODE_SUBAGENT_MODEL_FORCE CLAUDE_CODE_SUBAGENT_MODEL` once before dispatching. Pick the lowest tier that fits the question without asking:

| Tier | Model | Effort | Question | Example |
|---|---|---|---|---|
| fast | `haiku` | `low` | Locate, list, or map | "Where is the retry limit set, and what reads it?" |
| balanced | `sonnet` | `medium` | Trace a flow across modules | "How does a request get from the controller to the queue?" |
| strongest | `opus` | `high` | Find a root cause or judge architecture | "Why do two workers process the same job?" |

When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`, omit `model` and still pass `effort`. On Antigravity, omit both. If a dispatch fails because its model does not exist, report the failing alias (or `CLAUDE_CODE_SUBAGENT_MODEL` when forced) and ask; never fall back silently.

## 3. Write the dispatch

Dispatch a scout at the chosen model and effort with exactly this block. Paste nothing from files into it.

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
- One scout takes at most three questions about the same area and tier; other questions go to separate scouts.
- `KNOWN` holds facts, not guesses. Put guesses into `QUESTIONS` to test.
- Ask for a fix proposal only when the user asked for one, as a question.

## 4. Fan out

- Dispatch independent scouts together in one batch, at most three at a time unless the user asks for more.
- Questions that depend on another question's answer wait for it.

## 5. Use the report

A scout returns rows of `path:line — fact`, then `CONCLUSION:` of at most five lines.

- Treat `(unverified)` rows as leads; read the line yourself before relying on them.
- Open cited files only when the next step needs them.
- Report the conclusion and only the rows that matter.
- When prose replaces rows, a question is unanswered, or the reply is empty, dispatch once more (one tier higher if available) naming what is missing. A lead-in line or a line range is not a reason. After a second failure, search inline and tell the user.
- On `NO BRIEF`, search inline and tell the user that settings block reads of the plugin folder (see README).

## Harness actions

- **Dispatch scout.** Claude Code: `Agent` tool with `subagent_type: craft:scout`, passing `model` and `effort` from section 2. Antigravity: `invoke_subagent` with type `research` (session model runs).
