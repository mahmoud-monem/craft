from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from .dispatch import DispatchBlock, Role
from .prices import Request, Tokens
from .run import Dispatch, Run
from .timeline import Span

_Record = dict[str, Any]

_ASK_TOOL = "AskUserQuestion"
_NOT_A_MODEL = "<synthetic>"
_VERDICT_LINE = re.compile(r"^VERDICT:(.*)$", re.MULTILINE)


class NumbersNotAvailable(Exception):
    """No number of the run can be determined; the message is the reason."""


@dataclass(frozen=True)
class _SessionPart:
    """What a session that names the plan adds to the run."""

    window: Span | None
    dispatches: Mapping[str, Dispatch]  # by file name, which a copy in another session keeps
    main_records: Sequence[_Record]
    waiting: Sequence[Span]


class TranscriptStore:
    def __init__(self, config_folder: Path) -> None:
        self._config_folder = config_folder

    def run_of(self, plan: Path) -> Run:
        projects = self._config_folder / "projects"
        if not projects.is_dir():
            raise NumbersNotAvailable(f"no transcripts in {self._config_folder.name}")
        plan = plan.resolve()
        parts = [
            part
            for session_file in sorted(projects.glob("*/*.jsonl"))
            if (part := _session_part(session_file, plan))
        ]
        if not parts:
            raise NumbersNotAvailable("no dispatch names this plan")
        dispatches = {
            name: dispatch for part in parts for name, dispatch in part.dispatches.items()
        }
        if not any(dispatch.requests for dispatch in dispatches.values()):
            raise NumbersNotAvailable("unknown transcript format")
        return Run(
            windows=tuple(part.window for part in parts if part.window),
            dispatches=tuple(dispatches.values()),
            main_requests=_requests([record for part in parts for record in part.main_records]),
            waiting=tuple(span for part in parts for span in part.waiting),
        )


def _session_part(session_file: Path, plan: Path) -> _SessionPart | None:
    """None when no dispatch of the session names the plan."""
    subagents = _subagent_records(session_file, plan)
    blocks = {name: _dispatch_block(records) for name, records in subagents.items()}
    naming = {
        name: block for name, block in blocks.items() if block and block.plan.resolve() == plan
    }
    if not naming:
        return None
    named = _dispatches(naming, subagents)
    if not named:
        return _SessionPart(None, {}, (), ())
    window = Span(
        min(dispatch.span.start for dispatch in named.values()),
        max(dispatch.span.end for dispatch in named.values()),
    )
    without_plan = {
        name: _block_without_a_plan(plan) for name, block in blocks.items() if block is None
    }
    inside = {
        name: dispatch
        for name, dispatch in _dispatches(without_plan, subagents).items()
        if window.start <= dispatch.span.start <= window.end
    }
    records = _records(_read(session_file))
    return _SessionPart(
        window,
        {**named, **inside},
        [record for record in records if _is_stamped_within(record, window)],
        tuple(_waiting(records)),
    )


def _subagent_records(session_file: Path, plan: Path) -> dict[str, list[_Record]]:
    """By file name; empty when none of the files holds the text of the plan's path."""
    folder = session_file.with_suffix("") / "subagents"
    contents = {path.name: _read(path) for path in sorted(folder.rglob("*.jsonl"))}
    # A cheap look before parsing. The end of the path also matches a dispatch that
    # reached the plan through a symbolic link higher up.
    plan_text = "/".join(plan.parts[-2:]).encode()
    if not any(plan_text in content for content in contents.values()):
        return {}
    return {name: _records(content) for name, content in contents.items()}


def _dispatches(
    blocks: Mapping[str, DispatchBlock], records: Mapping[str, Sequence[_Record]]
) -> dict[str, Dispatch]:
    """Leave out a file in which no record says when it ran."""
    found = {name: _dispatch(block, records[name]) for name, block in blocks.items()}
    return {name: dispatch for name, dispatch in found.items() if dispatch}


def _block_without_a_plan(plan: Path) -> DispatchBlock:
    return DispatchBlock(plan, Role.OTHER, task=None, workdir=None, commit_range=None)


def _is_stamped_within(record: _Record, window: Span) -> bool:
    return "timestamp" in record and window.start <= _time(record) <= window.end


def _waiting(records: Sequence[_Record]) -> Iterator[Span]:
    """Yield the stretches in which the session waited for its user."""
    asked: dict[str, datetime] = {}
    turn_ended: datetime | None = None
    for record in records:
        if record.get("subtype") == "turn_duration":
            turn_ended = None if record.get("pendingBackgroundAgentCount") else _time(record)
        elif record["type"] == "assistant":
            for block in _blocks(record):
                if block.get("type") == "tool_use" and block.get("name") == _ASK_TOOL:
                    asked[block["id"]] = _time(record)
        elif record["type"] == "user":
            for block in _blocks(record):
                if block.get("type") == "tool_result" and block.get("tool_use_id") in asked:
                    yield Span(asked.pop(block["tool_use_id"]), _time(record))
            if turn_ended and (record.get("origin") or {}).get("kind") == "human":
                yield Span(turn_ended, _time(record))
            turn_ended = None


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise NumbersNotAvailable(f"cannot read {path.name}: {exc.strerror}") from exc


def _records(content: bytes) -> list[_Record]:
    records = []
    for line in content.splitlines():
        try:
            records.append(json.loads(line))
        except ValueError:
            # A broken or cut off line: the rest of the file still counts.
            continue
    return records


def _dispatch_block(records: Sequence[_Record]) -> DispatchBlock | None:
    prompts = (record["message"]["content"] for record in records if record["type"] == "user")
    # A file that was only just started holds no prompt.
    prompt = next(prompts, "")
    return DispatchBlock.parse(prompt)


def _dispatch(block: DispatchBlock, records: Sequence[_Record]) -> Dispatch | None:
    """None when no record says when the dispatch ran."""
    times = [_time(record) for record in records if "timestamp" in record]
    if not times:
        return None
    span = Span(min(times), max(times))
    return Dispatch(block, span, _requests(records), _verdict(records))


def _time(record: _Record) -> datetime:
    return datetime.fromisoformat(record["timestamp"])


def _requests(records: Sequence[_Record]) -> tuple[Request, ...]:
    # Several records repeat one message and its usage.
    messages = {
        record["message"]["id"]: record["message"]
        for record in records
        if record["type"] == "assistant"
    }.values()
    return tuple(
        Request(message["model"], _tokens(message["usage"]))
        for message in messages
        if "usage" in message and message["model"] != _NOT_A_MODEL
    )


def _tokens(usage: _Record) -> Tokens:
    try:
        return Tokens(
            usage["input_tokens"],
            usage["cache_creation"]["ephemeral_5m_input_tokens"],
            usage["cache_creation"]["ephemeral_1h_input_tokens"],
            usage["cache_read_input_tokens"],
            usage["output_tokens"],
        )
    except KeyError as exc:
        raise NumbersNotAvailable("unknown transcript format") from exc


def _verdict(records: Sequence[_Record]) -> str | None:
    texts = []
    for record in records:
        if record["type"] == "assistant":
            texts += [block["text"] for block in _blocks(record) if _has_words(block)]
    verdicts = _VERDICT_LINE.findall(texts[-1]) if texts else []
    return verdicts[-1].strip() if verdicts else None


def _has_words(block: _Record) -> bool:
    return block["type"] == "text" and bool(block["text"].strip())


def _blocks(record: _Record) -> list[_Record]:
    content = record["message"].get("content")
    return content if isinstance(content, list) else []
