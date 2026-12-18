# Google ADK

Python practice for the Google Agent Development Kit. Checked against ADK documentation (adk.dev, formerly google.github.io/adk-docs) and the `google-adk` 2.17.1 release on PyPI, 2026-12-18. Framework-independent rules (tool design, guardrails, evaluation, tracing) are in `agent-principles.md`; this file holds only what is specific to ADK. The documentation treats TypeScript, Go, Java and Kotlin as supported but with their own spelling, and some pages are Python-first, so check the language tab before copying.

## Rules

### Agents and composition

- **ADK-1** Create an `LlmAgent` (alias `Agent`) with a unique `name`, `model`, `instruction`, and a specific `description`. The name must be a valid identifier and not `user`. Other agents read `description` to decide whether to route to it.
- **ADK-2** Pass state into `instruction` with `{key}` templating. Use `{key?}` for a key that may be missing, because a missing plain key raises an error. For literal braces (JSON in an instruction), pass an `InstructionProvider` function `(context: ReadonlyContext) -> str` instead of a string. ADK does not inject state into its result.
- **ADK-3** Choose the composition by who picks the path. Fixed order: a workflow. Model picks the next specialist: an agent with `sub_agents`. See `agent-principles.md` for when to use a workflow at all.
- **ADK-4** Build fixed flows in new Python code with `Workflow` (`from google.adk import Workflow`), whose `edges` start at `"START"`. `SequentialAgent`, `ParallelAgent` and `LoopAgent` are deprecated in favor of `Workflow` in Python and construction emits a deprecation warning. Leave working legacy code alone.
- **ADK-5** In a legacy `LoopAgent`, set `max_iterations` and give a sub-agent a way to exit by setting `escalate` (`tool_context.actions.escalate = True`). The default `None` loops until escalation.
- **ADK-6** In a legacy `ParallelAgent`, give every branch its own `output_key` and read the keys in a later step. Branches share session state but not history, and a branch must not read a key another branch still writes.
- **ADK-7** Set `mode` only on sub-agents. `single_turn` means no user contact and an automatic return (and may run in parallel). `task` may ask the user, then returns by itself. `chat` (default) needs `transfer_to_agent` to return.
- **ADK-8** Use `AgentTool(agent=...)` when the parent must get the answer back and keep control. Use `sub_agents` when the specialist takes over the conversation. For inline delegation the documentation recommends a `single_turn` sub-agent.

### Function tools

- **ADK-9** Write each tool as a typed Python function with a docstring that states the purpose, each parameter and the return value. ADK builds the schema from the name, hints and docstring and adds no per-parameter text itself. Use no `*args` or `**kwargs`.
- **ADK-10** Give a parameter a default only when the model should not supply it. A parameter without a default is required. `Optional[T]` alone does not make it optional: add `= None`.
- **ADK-11** Return a `dict` with a `"status"` key and, on failure, an `"error_message"` the model can act on. A non-dict return is wrapped as `{"result": ...}`.
- **ADK-12** Declare context as a parameter annotated `ToolContext` (`from google.adk.tools import ToolContext`), any name. ADK injects it and hides it from the model. Do not mention it in the docstring.
- **ADK-13** Make tools `async` so the model's parallel tool calls run in parallel. Wrap an operation that outlives the turn in `LongRunningFunctionTool(func=...)`, which starts the work and returns a ticket.
- **ADK-14** Gate a risky tool with `FunctionTool(fn, require_confirmation=True)`, or pass an async predicate that returns `True` for the risky arguments. This does not work with `DatabaseSessionService` or `VertexAiSessionService`, which ADK-17 requires in production, so production uses the workaround under `When not to apply`.

### Sessions, state, memory, artifacts

- **ADK-15** Choose the state scope by key prefix: no prefix is this session, `user:` is all of one user's sessions, `app:` is all users, `temp:` is this invocation only. Use `temp:` for scratch values you do not want persisted.
- **ADK-16** Change state only through `output_key`, `tool_context.state` or `callback_context.state`, or `EventActions.state_delta`. Never edit `session.state` on a session you fetched, because it skips event history. Store serializable values and ids, not objects or connections.
- **ADK-17** Use `InMemorySessionService` for tests and local runs only. For production use `DatabaseSessionService` or `VertexAiSessionService`. Treat memory as a separate service: `add_session_to_memory` stores a finished session, and the `load_memory` tool (agent decides) or `preload_memory` tool (every turn) reads it.
- **ADK-18** Save files and large outputs as artifacts, not state. Pass `artifact_service` to the `Runner`, or `save_artifact` raises `ValueError`. Prefix the filename with `user:` to share it across a user's sessions.

### Callbacks, plugins and safety

- **ADK-19** Block in callbacks by returning a value. `before_model_callback` returns an `LlmResponse` to skip the model, `before_tool_callback` returns a `dict` to skip the tool and use it as the result, `before_agent_callback` returns `Content`. Return `None` to continue. Keep the documented parameter names (`callback_context`, `llm_request`, `tool`, `args`, `tool_context`), which are matched by keyword.
- **ADK-20** Put guardrails shared by every agent in a `BasePlugin`, registered through `App(plugins=[...])`. Plugin callbacks run before agent callbacks, and a non-`None` return skips the matching agent callback. Passing `plugins` to `Runner` is deprecated.
- **ADK-21** Read tool policy (allowed tables, read-only mode) from `ToolContext` state inside the tool, set by your code, not from the prompt or the model's arguments. For identity, escaping and sandboxing see `agent-principles.md`.

### Structured output, running and evaluation

- **ADK-22** Set `output_schema` to a Pydantic model for a JSON reply, and `output_key` to store the parsed result. With `tools`, some models do not support both natively and ADK adds a `set_model_response` tool, which is less reliable: use a separate formatting sub-agent. `input_schema` applies only when the agent runs as a tool.
- **ADK-23** Drive an agent with `Runner(agent=, app_name=, session_service=)`: `await session_service.create_session(...)`, then `async for event in runner.run_async(user_id=, session_id=, new_message=types.Content(...))`. Show a user only events where `event.is_final_response()` is true. Partial events are streaming chunks.
- **ADK-24** Evaluate with `*.evalset.json` files (`eval_set_id`, `name`, `description` and a list of `eval_cases`, each with `eval_id`, `conversation` and `session_input`) run by `adk eval <agent_dir> <evalset>` or `AgentEvaluator.evaluate` under pytest. Set thresholds in `test_config.json`. Without a config the defaults are `tool_trajectory_avg_score` 1.0 and `response_match_score` 0.8.
- **ADK-25** Use `adk web` only for development and debugging. It is not a production server. Define `root_agent` in `agent.py` of the agent folder so `adk run` and `adk web` find it.

## Examples

### ADK-4 Fixed flow as a graph

```python
# Bad: deprecated in ADK 2.0 for new code
from google.adk.agents import SequentialAgent
pipeline = SequentialAgent(name="invoice_flow", sub_agents=[extractor, checker, summarizer])

# Good
from google.adk import Workflow

def check_totals(node_input: str) -> str:
    """Plain function node: its return value is the next node's input."""
    return validate_totals(node_input)

pipeline = Workflow(
    name="invoice_flow",
    edges=[("START", extractor, check_totals, summarizer)],
)
```

### ADK-9 Function tool

```python
# Bad
def lookup(id, **kwargs):
    return db.get(id)

# Good
def get_order_status(order_id: str) -> dict:
    """Return the shipping status of one order.

    Args:
        order_id: Order number such as 'A-10442', from the customer's email.

    Returns:
        {"status": "success", "order_status": str} or
        {"status": "error", "error_message": str}.
    """
    order = orders.get(order_id)
    if order is None:
        return {"status": "error", "error_message": f"No order {order_id}. Ask the customer to re-check the number."}
    return {"status": "success", "order_status": order.status}
```

### ADK-16 State writes

```python
# Bad
session = await session_service.get_session(app_name=APP, user_id=uid, session_id=sid)
session.state["cart_total"] = 40          # skips event history, may not persist

# Good
def add_to_cart(sku: str, tool_context: ToolContext) -> dict:
    """Add a SKU to the cart."""
    cart = tool_context.state.get("cart", [])
    tool_context.state["cart"] = cart + [sku]
    tool_context.state["temp:last_sku"] = sku   # this invocation only
    return {"status": "success"}
```

### ADK-19 Tool guardrail

```python
# Bad: policy only in the prompt
agent = LlmAgent(name="refunds", model="gemini-flash-latest",
                 instruction="Never refund more than 100.", tools=[refund])

# Good: policy in code
def limit_refund(tool, args, tool_context):
    if args.get("amount", 0) > 100:
        return {"status": "error", "error_message": "Refunds above 100 need a manager."}
    return None   # continue

agent = LlmAgent(name="refunds", model="gemini-flash-latest",
                 instruction="Process refunds.", tools=[refund],
                 before_tool_callback=limit_refund)
```

### ADK-22 Structured output

```python
# Bad: tools plus schema on a model that lacks native support
LlmAgent(name="triage", model=MODEL, tools=[search_tickets], output_schema=Triage)

# Good: gather first, format in a second step
gatherer = LlmAgent(name="gatherer", model=MODEL, tools=[search_tickets],
                    output_key="ticket_facts")
formatter = LlmAgent(name="formatter", model=MODEL,
                     instruction="Summarize {ticket_facts} as a triage record.",
                     output_schema=Triage, output_key="triage")
```

### ADK-23 Runner loop

```python
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

session_service = InMemorySessionService()
await session_service.create_session(app_name="shop", user_id="u1", session_id="s1")
runner = Runner(agent=root_agent, app_name="shop", session_service=session_service)

message = types.Content(role="user", parts=[types.Part(text="Where is order A-10442?")])
async for event in runner.run_async(user_id="u1", session_id="s1", new_message=message):
    if event.is_final_response():
        print(event.content.parts[0].text)
```

### ADK-14 Confirmation

```python
# Bad: relies on the model asking first
tools = [refund_order]

# Good
from google.adk.tools import FunctionTool
tools = [FunctionTool(refund_order, require_confirmation=True)]
```

## When not to apply

- ADK-4: when a project pins an ADK 1.x release, the template agents are the supported API. Use them and plan the move.
- ADK-8: when the specialist must hold a multi-turn conversation with the user, use `sub_agents` and accept the handover.
- ADK-14: when `DatabaseSessionService` is required, build the check into the tool and return a status the caller can approve, or use a long-running tool.
- ADK-17: `InMemorySessionService` is also right for unit tests of agent logic.
- ADK-22: when a model supports `output_schema` with tools natively, one agent is enough. Test it on your model first.

## Sources

- [LLM agents](https://adk.dev/agents/llm-agents/), ADK documentation. Supports ADK-1, ADK-2, ADK-22.
- [Workflows overview](https://adk.dev/workflows/), ADK documentation. Supports ADK-3.
- [Graph-based workflows](https://adk.dev/graphs/), ADK documentation. Supports ADK-4 (the `Workflow` class and `edges`).
- [Custom agents](https://adk.dev/agents/custom-agents/), ADK documentation. Supports ADK-4 (deprecation in favor of `Workflow`, deprecation warning).
- [Loop agents](https://adk.dev/agents/workflow-agents/loop-agents/), ADK documentation. Supports ADK-5, and ADK-4 (deprecation banner).
- [Parallel agents](https://adk.dev/agents/workflow-agents/parallel-agents/), ADK documentation. Supports ADK-6, and ADK-4 (deprecation banner).
- [Collaborative workflows](https://adk.dev/workflows/collaboration/), ADK documentation. Supports ADK-7.
- [Function tools](https://adk.dev/tools-custom/function-tools/), ADK documentation. Supports ADK-8, ADK-9, ADK-10, ADK-11, ADK-12, ADK-13.
- [Tool confirmation](https://adk.dev/tools-custom/confirmation/), ADK documentation. Supports ADK-14.
- [State](https://adk.dev/sessions/state/), ADK documentation. Supports ADK-2 (`InstructionProvider`), ADK-15, ADK-16, ADK-17.
- [Session](https://adk.dev/sessions/session/) and [Memory](https://adk.dev/sessions/memory/), ADK documentation. Supports ADK-17.
- [Artifacts](https://adk.dev/artifacts/), ADK documentation. Supports ADK-18.
- [Callbacks](https://adk.dev/callbacks/) and [Types of callbacks](https://adk.dev/callbacks/types-of-callbacks/), ADK documentation. Supports ADK-19.
- [Plugins](https://adk.dev/plugins/), ADK documentation. Supports ADK-20.
- [Safety and security](https://adk.dev/safety/), ADK documentation. Supports ADK-21.
- [Event loop](https://adk.dev/runtime/event-loop/) and [Agent team tutorial](https://adk.dev/tutorials/agent-team/), ADK documentation. Supports ADK-23.
- [Evaluate agents](https://adk.dev/evaluate/), ADK documentation. Supports ADK-24.
- [Get started with Python](https://adk.dev/get-started/python/), ADK documentation. Supports ADK-25.
