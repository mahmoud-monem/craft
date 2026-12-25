from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .dispatch import DispatchBlock, Role
from .records import (
    UNKNOWN_FORMAT,
    NumbersNotAvailable,
    Record,
    blocks_of,
    has_known_shape,
    is_from_the_user,
    prompt_of,
    requests_of,
    time_of,
    verdict_of,
)
from .run import Dispatch, Run
from .timeline import Span

_ASK_TOOL = "AskUserQuestion"


@dataclass(frozen=True)
class _SessionPart:
    """What a session that names the plan adds to the run."""

    window: Span
    dispatches: Mapping[str, Dispatch]  # by file name, which a copy in another session keeps
    main_records: Sequence[Record]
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
            raise NumbersNotAvailable(UNKNOWN_FORMAT)
        return Run(
            windows=tuple(part.window for part in parts),
            dispatches=tuple(dispatches.values()),
            main_requests=requests_of([record for part in parts for record in part.main_records]),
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
    """None when no dispatch of the session, plan reviews aside, names the plan."""
    subagents = _subagent_records(contents, plan)
    every_block = {
        name: _dispatch_block(contents[name], records, plan)
        for name, records in subagents.items()
    }
    # Reviewing a plan is part of planning, which a run does not include.
    blocks = {
        name: block
        for name, block in every_block.items()
        if not (block and block.is_plan_review)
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


def _subagent_records(contents: Mapping[str, bytes], plan: Path) -> dict[str, list[Record]]:
    """By file name; empty when none of the files holds the text of the plan's path."""
    if not any(_holds_path_of(content, plan) for content in contents.values()):
        return {}
    return {name: _records(content) for name, content in contents.items()}


def _holds_path_of(content: bytes, plan: Path) -> bool:
    # A cheap look before parsing. The end of the path also matches a dispatch that
    # reached the plan through a symbolic link higher up.
    return "/".join(plan.parts[-2:]).encode() in content


def _dispatches(
    blocks: Mapping[str, DispatchBlock], records: Mapping[str, Sequence[Record]]
) -> dict[str, Dispatch]:
    """Leave out a file in which no record says when it ran."""
    found = {name: _dispatch(block, records[name]) for name, block in blocks.items()}
    return {name: dispatch for name, dispatch in found.items() if dispatch}


def _block_without_a_plan(plan: Path) -> DispatchBlock:
    return DispatchBlock(plan, Role.OTHER, task=None, workdir=None, commit_range=None)


def _is_stamped_within(record: Record, window: Span) -> bool:
    return "timestamp" in record and window.start <= time_of(record) <= window.end


def _is_stamped_outside(record: Record, window: Span) -> bool:
    """False for a record that does not say when it was written."""
    return isinstance(record.get("timestamp"), str) and not _is_stamped_within(record, window)


def _waiting(records: Sequence[Record], window: Span) -> Iterator[Span]:
    """Yield the stretches in which the session waited for its user."""
    asked: dict[str, datetime] = {}
    turn_ended: datetime | None = None
    for record in records:
        # A record of another shape is left only outside the window, where it is not
        # one of the run and is passed over, unless it may end a wait of the run.
        if not has_known_shape(record):
            if _may_end_a_wait_of_the_run(record, (*asked.values(), turn_ended), window):
                raise NumbersNotAvailable(UNKNOWN_FORMAT)
        elif record.get("subtype") == "turn_duration":
            turn_ended = None if record.get("pendingBackgroundAgentCount") else time_of(record)
        elif record["type"] == "assistant":
            turn_ended = None  # the session works again
            for block in blocks_of(record):
                if block.get("type") == "tool_use" and block.get("name") == _ASK_TOOL:
                    asked[block["id"]] = time_of(record)
        elif record["type"] == "user":
            for block in blocks_of(record):
                if block.get("type") == "tool_result" and block.get("tool_use_id") in asked:
                    yield Span(asked.pop(block["tool_use_id"]), time_of(record))
            # A record of neither kind, such as the summary of a compacted session, is
            # not the user's and changes nothing.
            origin = (record.get("origin") or {}).get("kind")
            if turn_ended and origin == "human":
                yield Span(turn_ended, time_of(record))
            if origin in ("human", "task-notification"):
                turn_ended = None


def _may_end_a_wait_of_the_run(
    record: Record, open_since: Sequence[datetime | None], window: Span
) -> bool:
    if not is_from_the_user(record) or not any(
        since and since <= window.end for since in open_since
    ):
        return False
    return _is_stamped_outside(record, window) and time_of(record) > window.end


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise NumbersNotAvailable(f"cannot read {path.name}: {exc.strerror}") from exc


def _records(content: bytes) -> list[Record]:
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


def _check_shape(records: Sequence[Record]) -> None:
    """Make sure of every field that is read from a record of the run."""
    if not all(map(has_known_shape, records)):
        raise NumbersNotAvailable(UNKNOWN_FORMAT)


def _dispatch_block(
    content: bytes, records: Sequence[Record], plan: Path
) -> DispatchBlock | None:
    """None when the prompt names no plan, or there is no prompt to name one."""
    prompt = prompt_of(records)
    if prompt is not None:
        return DispatchBlock.parse(prompt)
    # A file just started, or a fork, may hold no words of the user yet. That is no
    # other format as long as its records can be read.
    if _holds_path_of(content, plan):
        _check_shape(records)
    return None


def _dispatch(block: DispatchBlock, records: Sequence[Record]) -> Dispatch | None:
    """None when no record says when the dispatch ran."""
    times = [time_of(record) for record in records if "timestamp" in record]
    if not times:
        return None
    span = Span(min(times), max(times))
    return Dispatch(block, span, requests_of(records), verdict_of(records))
