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
_UNKNOWN_FORMAT = "unknown transcript format"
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
        parts = _session_parts(projects, plan.resolve())
        dispatches = {
            name: dispatch for part in parts for name, dispatch in part.dispatches.items()
        }
        if not any(dispatch.requests for dispatch in dispatches.values()):
            raise NumbersNotAvailable(_UNKNOWN_FORMAT)
        return Run(
            windows=tuple(part.window for part in parts if part.window),
            dispatches=tuple(dispatches.values()),
            main_requests=_requests([record for part in parts for record in part.main_records]),
            waiting=tuple(span for part in parts for span in part.waiting),
        )


def _session_parts(projects: Path, plan: Path) -> list[_SessionPart]:
    parts = []
    unread_elsewhere: list[NumbersNotAvailable] = []
    for session_file in sorted(projects.glob("*/*.jsonl")):
        contents, failures = _subagent_contents(session_file)
        part = _session_part(session_file, contents, plan)
        if part is None:
            # Not known to be a session of the run, so this matters only if none is.
            unread_elsewhere += failures
        elif failures:
            raise failures[0]
        else:
            parts.append(part)
    if parts:
        return parts
    if unread_elsewhere:
        raise unread_elsewhere[0]
    raise NumbersNotAvailable("no dispatch names this plan")


def _session_part(
    session_file: Path, contents: Mapping[str, bytes], plan: Path
) -> _SessionPart | None:
    """None when no dispatch of the session names the plan."""
    subagents = _subagent_records(contents, plan)
    blocks = {
        name: _dispatch_block(contents[name], records, plan)
        for name, records in subagents.items()
    }
    naming = {
        name: block for name, block in blocks.items() if block and block.plan.resolve() == plan
    }
    if not naming:
        return None
    # A file without a plan line may belong to the run, so it has to be readable too.
    for name, block in blocks.items():
        if name in naming or block is None:
            _check_shape(subagents[name])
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
    _check_shape([record for record in records if not _is_stamped_outside(record, window)])
    return _SessionPart(
        window,
        {**named, **inside},
        [record for record in records if _is_stamped_within(record, window)],
        tuple(_waiting(records, window)),
    )


def _subagent_contents(
    session_file: Path,
) -> tuple[dict[str, bytes], list[NumbersNotAvailable]]:
    """By file name, and why each of the other files could not be read."""
    contents = {}
    failures = []
    for path in sorted((session_file.with_suffix("") / "subagents").rglob("*.jsonl")):
        try:
            contents[path.name] = _read(path)
        except NumbersNotAvailable as exc:
            failures.append(exc)
    return contents, failures


def _subagent_records(contents: Mapping[str, bytes], plan: Path) -> dict[str, list[_Record]]:
    """By file name; empty when none of the files holds the text of the plan's path."""
    if not any(_holds_path_of(content, plan) for content in contents.values()):
        return {}
    return {name: _records(content) for name, content in contents.items()}


def _holds_path_of(content: bytes, plan: Path) -> bool:
    # A cheap look before parsing. The end of the path also matches a dispatch that
    # reached the plan through a symbolic link higher up.
    return "/".join(plan.parts[-2:]).encode() in content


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


def _is_stamped_outside(record: _Record, window: Span) -> bool:
    """False for a record that does not say when it was written."""
    return isinstance(record.get("timestamp"), str) and not _is_stamped_within(record, window)


def _waiting(records: Sequence[_Record], window: Span) -> Iterator[Span]:
    """Yield the stretches in which the session waited for its user."""
    asked: dict[str, datetime] = {}
    turn_ended: datetime | None = None
    for record in records:
        # A record of another shape is left only outside the window, where it is not
        # one of the run and is passed over, unless it may end a wait of the run.
        if not _has_known_shape(record):
            if _may_end_a_wait_of_the_run(record, (*asked.values(), turn_ended), window):
                raise NumbersNotAvailable(_UNKNOWN_FORMAT)
        elif record.get("subtype") == "turn_duration":
            turn_ended = None if record.get("pendingBackgroundAgentCount") else _time(record)
        elif record["type"] == "assistant":
            turn_ended = None  # the session works again
            for block in _blocks(record):
                if block.get("type") == "tool_use" and block.get("name") == _ASK_TOOL:
                    asked[block["id"]] = _time(record)
        elif record["type"] == "user":
            for block in _blocks(record):
                if block.get("type") == "tool_result" and block.get("tool_use_id") in asked:
                    yield Span(asked.pop(block["tool_use_id"]), _time(record))
            # A record of neither kind, such as the summary of a compacted session, is
            # not the user's and changes nothing.
            origin = (record.get("origin") or {}).get("kind")
            if turn_ended and origin == "human":
                yield Span(turn_ended, _time(record))
            if origin in ("human", "task-notification"):
                turn_ended = None


def _may_end_a_wait_of_the_run(
    record: _Record, open_since: Sequence[datetime | None], window: Span
) -> bool:
    if not _is_from_the_user(record) or not any(
        since and since <= window.end for since in open_since
    ):
        return False
    return _is_stamped_outside(record, window) and _time(record) > window.end


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise NumbersNotAvailable(f"cannot read {path.name}: {exc.strerror}") from exc


def _records(content: bytes) -> list[_Record]:
    records = []
    for line in content.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            # A broken or cut off line: the rest of the file still counts.
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def _check_shape(records: Sequence[_Record]) -> None:
    """Make sure of every field that is read from a record of the run."""
    if not all(map(_has_known_shape, records)):
        raise NumbersNotAvailable(_UNKNOWN_FORMAT)


def _has_known_shape(record: _Record) -> bool:
    match record:
        case {"timestamp": at} if not isinstance(at, str):
            return False
        case {"type": "user", "origin": origin} if not isinstance(origin, dict | None):
            return False
        case {"type": "user", "timestamp": _, "message": {"content": str()}}:
            return True
        case {"type": "user", "timestamp": _, "message": {"content": [*blocks]}}:
            return all(map(_is_known_block, blocks))
        case {
            "type": "assistant",
            "timestamp": _,
            "message": {
                "id": str(),
                "model": str(),
                "content": [*blocks],
                "usage": {
                    "input_tokens": int(),
                    "cache_creation": {
                        "ephemeral_5m_input_tokens": int(),
                        "ephemeral_1h_input_tokens": int(),
                    },
                    "cache_read_input_tokens": int(),
                    "output_tokens": int(),
                },
            },
        }:
            return all(map(_is_known_block, blocks))
        case {"type": "user" | "assistant"}:
            return False
        case {"subtype": "turn_duration"} if "timestamp" not in record:
            return False
        case {"type": str()}:
            return True
        case _:
            return False


def _is_known_block(block: object) -> bool:
    match block:
        case (
            {"type": "text", "text": str()}
            | {"type": "tool_use", "id": str(), "name": str()}
            | {"type": "tool_result", "tool_use_id": str()}
        ):
            return True
        case {"type": "text" | "tool_use" | "tool_result"}:
            return False
        case {"type": str()}:
            return True
        case _:
            return False


def _dispatch_block(
    content: bytes, records: Sequence[_Record], plan: Path
) -> DispatchBlock | None:
    """None when the prompt names no plan, or there is no prompt to name one."""
    prompt = _prompt(records)
    if prompt is not None:
        return DispatchBlock.parse(prompt)
    # A file just started, or a fork, may hold no words of the user yet. That is no
    # other format as long as its records can be read.
    if _holds_path_of(content, plan):
        _check_shape(records)
    return None


def _prompt(records: Sequence[_Record]) -> str | None:
    """The words of the first record from the user; None when they cannot be read."""
    # A forked agent starts with a reply, so the first record of all is not it.
    match next(filter(_is_from_the_user, records), None):
        case {"type": "user", "message": {"content": str(words)}}:
            return words
        case {"type": "user", "message": {"content": [*blocks]}}:
            return _words(blocks) or None
    return None


def _is_from_the_user(record: _Record) -> bool:
    """By either mark, so that a prompt that lacks one of them is not passed over."""
    match record:
        case {"type": "user"} | {"message": {"role": "user"}}:
            return True
    return False


def _words(blocks: list[object]) -> str:
    words = []
    for block in blocks:
        match block:
            case {"type": "text", "text": str(text)}:
                words.append(text)
    return "\n".join(words)


def _dispatch(block: DispatchBlock, records: Sequence[_Record]) -> Dispatch | None:
    """None when no record says when the dispatch ran."""
    times = [_time(record) for record in records if "timestamp" in record]
    if not times:
        return None
    span = Span(min(times), max(times))
    return Dispatch(block, span, _requests(records), _verdict(records))


def _time(record: _Record) -> datetime:
    try:
        at = datetime.fromisoformat(record["timestamp"])
    except ValueError as exc:
        raise NumbersNotAvailable(_UNKNOWN_FORMAT) from exc
    # A time without a zone cannot be compared with the others.
    if at.tzinfo is None:
        raise NumbersNotAvailable(_UNKNOWN_FORMAT)
    return at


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
        if message["model"] != _NOT_A_MODEL
    )


def _tokens(usage: _Record) -> Tokens:
    return Tokens(
        usage["input_tokens"],
        usage["cache_creation"]["ephemeral_5m_input_tokens"],
        usage["cache_creation"]["ephemeral_1h_input_tokens"],
        usage["cache_read_input_tokens"],
        usage["output_tokens"],
    )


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
