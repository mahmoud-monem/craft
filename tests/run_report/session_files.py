"""Write made-up Claude Code sessions into a configuration folder."""

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from tests.checker.tree import write_tree

PLAN = "/work/docs/dev/feature/plan.md"


def moment(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 24, hour, minute, tzinfo=UTC)


def user(at: datetime, content: object, **fields: object) -> dict:
    message = {"role": "user", "content": content}
    return {"type": "user", "timestamp": at.isoformat(), "message": message, **fields}


def assistant(
    at: datetime,
    *blocks: dict,
    message_id: str | None = None,
    model: str = "claude-sonnet-5-6",
    output: int = 1,
) -> dict:
    usage = {
        "input_tokens": 2,
        "cache_creation": {"ephemeral_5m_input_tokens": 3, "ephemeral_1h_input_tokens": 4},
        "cache_read_input_tokens": 5,
        "output_tokens": output,
    }
    message = {
        "id": message_id or at.isoformat(),
        "model": model,
        "content": list(blocks),
        "usage": usage,
    }
    return {"type": "assistant", "timestamp": at.isoformat(), "message": message}


def turn_ended(at: datetime, **fields: object) -> dict:
    return {"type": "system", "subtype": "turn_duration", "timestamp": at.isoformat(), **fields}


def text(words: str) -> dict:
    return {"type": "text", "text": words}


def dispatched(
    start: datetime,
    end: datetime,
    *,
    role: str = "builder",
    task: str = "1",
    plan: str | None = PLAN,
    reply: str = "STATUS: done",
    findings: str = "",
    workdir: Path | None = None,
    diff: str | None = None,
    part: str | None = None,
    scope: str | None = None,
    output: int = 1,
) -> list[dict]:
    lines = [f"ROLE: {role}", f"TASK: {task}"]
    lines += ["SCOPE: part", f"PART: {part}"] if part else []
    lines += [f"SCOPE: {scope}"] if scope else []
    lines += [f"PLAN: {plan}"] if plan else []
    lines += [f"WORKDIR: {workdir}"] if workdir else []
    lines += [f"DIFF: {diff}"] if diff else []
    lines += [f"FINDINGS: {findings}"] if findings else []
    return [user(start, "\n".join(lines)), assistant(end, text(reply), output=output)]


def wrote_start(at: datetime, output: int = 1) -> dict:
    """The reply that writes the start of a native session into the plan."""
    line = f"Mode: native since {at:%Y-%m-%dT%H:%M:%SZ}"
    call = {"type": "tool_use", "id": "w1", "name": "Edit", "input": {"new_string": line}}
    return assistant(at, call, output=output)


def write_session(
    config_folder: Path,
    session: str,
    subagents: Mapping[str, Sequence[dict | str]],
    records: Sequence[dict | str] = (),
) -> None:
    files = {f"{session}.jsonl": _lines(records)}
    for agent, agent_records in subagents.items():
        files[f"{session}/subagents/agent-{agent}.jsonl"] = _lines(agent_records)
    write_tree(config_folder / "projects" / "-work", files)


def _lines(records: Sequence[dict | str]) -> str:
    """A string is written as it is, to make a broken line."""
    return "".join(
        f"{record if isinstance(record, str) else json.dumps(record)}\n" for record in records
    )
