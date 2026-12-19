# Phase 2 — Design

Agree on the high-level architecture. Class-level design belongs to the plan, in phase 4.

## Steps

1. Read the discovery summary, the project's rule files and the code the change touches. Use the scout skill for a broad question. When the design adds a component, a layer or a boundary, use the sections "Scope and size" and "Objects and layers" of [core.md](../references/core.md). Open [clean-architecture.md](../references/clean-architecture.md) or [pragmatic-engineering.md](../references/pragmatic-engineering.md) only for a rule you need in full.
2. Present two or three approaches with their trade-offs (complexity, risk, fit with the existing architecture, cost to change later) and a recommendation. When only one approach is reasonable, say so and why. Do not invent alternatives. Ask the user to choose.
3. Settle the points below. Ask the user where a real choice exists. State the rest as decisions.
   - Components and their responsibilities.
   - Layer boundaries and the direction of dependencies.
   - Data flow.
   - Data model.
   - External contracts: APIs, events, schemas.
   - Error-handling strategy.
   - Test strategy: what is unit-tested and what is integration-tested.
4. Write the design report in chat and ask the user to read it carefully. **Gate.**

## Rules

- Follow the architecture the project already has. A different pattern needs a reason the user accepts.
- Choose the simplest design that meets the acceptance criteria. Every new layer, interface or abstraction names the problem it solves today.
- Stay at the level of components. No class names, method signatures or code here.
- Draw diagrams as plain text. Terminals do not render Mermaid.
- On a change request, revise the report, say what changed, and ask again.

## Design report

```
# Design report: <title>

## Decisions from discovery
<the goal, scope and rules in a few lines>

## Approach
<the chosen approach and why; each rejected approach in one line>

## Components
| Component | Responsibility | New or changed |

## Boundaries and dependencies
<plain-text diagram; an arrow means "depends on">

## Data flow
<numbered steps for each main scenario>

## Data model
<entities, fields that matter, relations>

## External contracts
<endpoints, events or schemas, with their shape>

## Error handling
<which failures exist, where each is handled, what the caller sees>

## Test strategy
<unit: what; integration: what; anything that cannot be automated>

## Risks and open points
<list, or "none">
```

End the report with: "Please read this design carefully. Reply `approved` to continue to the spec, or tell me what to change."
