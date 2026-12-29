from __future__ import annotations

import json
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from .dispatch import DispatchBlock, Role
from .plan_file import native_start_line
from .records import (
    UNKNOWN_FORMAT,
    NumbersNotAvailable,
    Record,
    blocks_of,
    has_known_shape,
    is_from_the_user,
    is_reply,
    prompt_of,
    requests_of,
    time_of,
    verdict_of,
)
from .run import Dispatch, Mode, Run, has_builder
from .timeline import Span, Timeline

_ASK_TOOL = "AskUserQuestion"


@dataclass(frozen=True)
class _Session:
    """A session of the run, as read before its window is known."""

    file: Path
    starts: Sequence[datetime]  # the native starts that belong to it
    is_superseded_copy: bool  # another copy of it took its starts, so its waits do not count
    named: Mapping[str, Dispatch]  # by file name, the dispatches that name the plan
    unnamed: Mapping[str, Dispatch]  # those without a plan line, which may belong to it


@dataclass(frozen=True)
class _SessionPart:
    """What a session of the run adds to it."""

    window: Span
    dispatches: Mapping[str, Dispatch]  # by file name, which a copy in another session keeps
    main_records: Sequence[Record]
    waiting: Sequence[Span]


class TranscriptStore:
    def __init__(self, config_folder: Path) -> None:
        self._config_folder = config_folder

    def run_of(
        self,
        plan: Path,
        native_starts: Sequence[datetime] = (),
        tick_times: Sequence[datetime] = (),
    ) -> Run:
        projects = self._config_folder / "projects"
        if not projects.is_dir():
            raise NumbersNotAvailable(f"no transcripts in {self._config_folder.name}")
        sessions = _sessions_of_run(projects, plan.resolve(), native_starts)
        parts = _session_parts(sessions, native_starts, tick_times)
        dispatches = {
            name: dispatch for part in parts for name, dispatch in part.dispatches.items()
        }
        # A native session may dispatch nothing; the shape of its records is checked.
        if not native_starts and not any(dispatch.requests for dispatch in dispatches.values()):
            raise NumbersNotAvailable(UNKNOWN_FORMAT)
        return Run(
            windows=tuple(part.window for part in parts),
            dispatches=tuple(dispatches.values()),
            main_requests=requests_of([record for part in parts for record in part.main_records]),
            waiting=tuple(span for part in parts for span in part.waiting),
            mode=_mode_of(native_starts, dispatches.values()),
        )


def _mode_of(
    native_starts: Sequence[datetime], dispatches: Iterable[Dispatch]
) -> Mode | None:
    """None without a native start and without a builder: nothing says who built."""
    built_by_builders = has_builder(dispatches)
    if not native_starts:
        return Mode.SUBAGENTS if built_by_builders else None
    return Mode.BOTH if built_by_builders else Mode.NATIVE


def _sessions_of_run(
    projects: Path, plan: Path, native_starts: Sequence[datetime]
) -> list[_Session]:
    sessions = []
    unread_elsewhere: list[NumbersNotAvailable] = []
    session_files = sorted(projects.glob("*/*.jsonl"))
    owned = _starts_by_session(session_files, native_starts)
    for session_file in session_files:
        session, failures = _session(session_file, plan, owned.get(session_file))
        if session is None:
            # Not known to be a session of the run, so this matters only if none is.
            unread_elsewhere += failures
        elif failures:
            raise failures[0]
        else:
            sessions.append(session)
    if sessions:
        return sessions
    if unread_elsewhere:
        raise unread_elsewhere[0]
    raise NumbersNotAvailable("no dispatch names this plan")


def _session_parts(
    sessions: Sequence[_Session],
    native_starts: Sequence[datetime],
    tick_times: Sequence[datetime],
) -> list[_SessionPart]:
    named = {name: dispatch for session in sessions for name, dispatch in session.named.items()}
    parts = []
    for session in sessions:
        # By file name, so that a copy of a session does not count as another one.
        elsewhere = [
            dispatch.span.start for name, dispatch in named.items() if name not in session.named
        ]
        part = _session_part(session, (*native_starts, *elsewhere), tick_times)
        if part:
            parts.append(part)
    if not parts:
        raise NumbersNotAvailable("no dispatch and no tick follows the native start")
    return parts


def _starts_by_session(
    session_files: Sequence[Path], native_starts: Sequence[datetime]
) -> dict[Path, list[datetime]]:
    """Give each start to the session whose main transcript held its line first.

    A copy of a session has the records of the original, so several may be first. They
    are one session, and the start belongs to the copy with the latest reply. The other
    copies are listed too, with no start from it.
    """
    if not native_starts:
        return {}
    held, unread = _collect_start_times(session_files, native_starts)
    _require_all_starts(native_starts, held, unread)
    return _assign_start_owners(held)


def _collect_start_times(
    session_files: Sequence[Path], native_starts: Sequence[datetime]
) -> tuple[dict[datetime, dict[Path, datetime]], list[NumbersNotAvailable]]:
    held: dict[datetime, dict[Path, datetime]] = {}
    unread: list[NumbersNotAvailable] = []
    for session_file in session_files:
        try:
            content = _read(session_file)
        except NumbersNotAvailable as exc:
            # It matters only when no other transcript holds a start.
            unread.append(exc)
            continue
        _record_session_starts(session_file, content, native_starts, held)
    return held, unread


def _record_session_starts(
    session_file: Path,
    content: bytes,
    native_starts: Sequence[datetime],
    held: dict[datetime, dict[Path, datetime]],
) -> None:
    for start in native_starts:
        held_at = _first_time_of(content, native_start_line(start).encode())
        if held_at:
            held.setdefault(start, {})[session_file] = held_at


def _require_all_starts(
    native_starts: Sequence[datetime],
    held: Mapping[datetime, Mapping[Path, datetime]],
    unread: Sequence[NumbersNotAvailable],
) -> None:
    for start in native_starts:
        if start in held:
            continue
        if unread:
            raise unread[0]
        line = native_start_line(start)
        raise NumbersNotAvailable(f"no session holds the plan line: {line}")


def _assign_start_owners(
    held: Mapping[datetime, Mapping[Path, datetime]],
) -> dict[Path, list[datetime]]:
    owned: dict[Path, list[datetime]] = {}
    for start, held_at in held.items():
        first = min(held_at.values())
        copies = [session_file for session_file, at in held_at.items() if at == first]
        for copy in copies:
            owned.setdefault(copy, [])
        owned[max(copies, key=_time_of_last_reply)].append(start)
    return owned


def _time_of_last_reply(session_file: Path) -> datetime:
    """The earliest time there is for a session that holds no reply."""
    replies = filter(is_reply, _records(_read(session_file)))
    return max(_times_of(replies), default=datetime.min.replace(tzinfo=UTC))


def _first_time_of(content: bytes, words: bytes) -> datetime | None:
    """The time of the earliest record that holds the words; None when none does."""
    if words not in content:
        return None
    holding = _records(b"\n".join(line for line in content.splitlines() if words in line))
    return min(_times_of(holding), default=None)


def _session(
    session_file: Path, plan: Path, starts: Sequence[datetime] | None
) -> tuple[_Session | None, list[NumbersNotAvailable]]:
    """No session when it has no start and no dispatch of it, plan reviews aside, names
    the plan. With it, why each of its subagent files could not be read.

    The starts are None for a session that holds the line of none, and empty for a copy
    that lost each of those it holds.
    """
    contents, failures = _subagent_contents(session_file)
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
    if not naming and not starts:
        return None, failures
    # A file without a plan line may belong to the run, so it has to be readable too.
    for name, block in blocks.items():
        if name in naming or block is None:
            _check_shape(subagents[name])
    without_plan = {
        name: _block_without_a_plan(plan) for name, block in blocks.items() if block is None
    }
    session = _Session(
        session_file,
        starts or (),
        starts is not None and not starts,
        _dispatches(naming, subagents),
        _dispatches(without_plan, subagents),
    )
    return session, failures


def _session_part(
    session: _Session, stops: Sequence[datetime], tick_times: Sequence[datetime]
) -> _SessionPart | None:
    """None when the session has neither a dispatch for the plan nor a tick."""
    records = _records(_read(session.file))
    ticks = []
    if session.starts:
        last_record = max(_times_of(records))
        written_by_then = [tick for tick in tick_times if tick <= last_record]
        ticks = _ticks_of(session.starts, stops, written_by_then)
    spans = [dispatch.span for dispatch in session.named.values()]
    ends = [*(span.end for span in spans), *ticks]
    if not ends:
        return None
    window = Span(min([*(span.start for span in spans), *session.starts]), max(ends))
    inside = {
        name: dispatch
        for name, dispatch in session.unnamed.items()
        if window.start <= dispatch.span.start <= window.end
    }
    _check_shape([record for record in records if not _is_stamped_outside(record, window)])
    return _SessionPart(
        window,
        {**session.named, **inside},
        [record for record in records if _is_stamped_within(record, window)],
        _counted_waits(session, records, window),
    )


def _counted_waits(
    session: _Session, records: Sequence[Record], window: Span
) -> tuple[Span, ...]:
    if session.is_superseded_copy:
        return ()
    waits = _waiting(records, window)
    # A native session may hold the records of another one, up to where it was copied
    # from it. A wait outside its own window would hide the work of that session.
    if session.starts:
        return Timeline(waits).within(window).spans
    return tuple(waits)


def _ticks_of(
    starts: Sequence[datetime], stops: Sequence[datetime], tick_times: Sequence[datetime]
) -> list[datetime]:
    """The ticks after each of the starts, up to the first of the stops that follows it."""
    ticks = []
    for start in starts:
        stop = min((later for later in stops if later > start), default=None)
        ticks += [tick for tick in tick_times if start <= tick and (stop is None or tick <= stop)]
    return ticks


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
        if not has_known_shape(record):
            _raise_if_wait_ended(record, (*asked.values(), turn_ended), window)
            continue
        if record.get("subtype") == "turn_duration":
            turn_ended = None if record.get("pendingBackgroundAgentCount") else time_of(record)
        elif record["type"] == "assistant":
            turn_ended = None  # the session works again
            _record_assistant_asks(record, asked)
        elif record["type"] == "user":
            spans, turn_ended = _pop_user_wait_spans(record, asked, turn_ended)
            yield from spans


def _raise_if_wait_ended(
    record: Record, open_since: Sequence[datetime | None], window: Span
) -> None:
    # A record of another shape is left only outside the window, where it is not
    # one of the run and is passed over, unless it may end a wait of the run.
    if _may_end_a_wait_of_the_run(record, open_since, window):
        raise NumbersNotAvailable(UNKNOWN_FORMAT)


def _record_assistant_asks(record: Record, asked: dict[str, datetime]) -> None:
    for block in blocks_of(record):
        if block.get("type") == "tool_use" and block.get("name") == _ASK_TOOL:
            asked[block["id"]] = time_of(record)


def _pop_user_wait_spans(
    record: Record, asked: dict[str, datetime], turn_ended: datetime | None
) -> tuple[list[Span], datetime | None]:
    at = time_of(record)
    spans = [
        Span(asked.pop(block["tool_use_id"]), at)
        for block in blocks_of(record)
        if block.get("type") == "tool_result" and block.get("tool_use_id") in asked
    ]
    # A record of neither kind, such as the summary of a compacted session, is
    # not the user's and changes nothing.
    origin = (record.get("origin") or {}).get("kind")
    if turn_ended and origin == "human":
        spans.append(Span(turn_ended, at))
    next_turn_ended = None if origin in ("human", "task-notification") else turn_ended
    return spans, next_turn_ended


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


def _times_of(records: Iterable[Record]) -> Iterator[datetime]:
    """The times of the records that say when they were written."""
    return (time_of(record) for record in records if isinstance(record.get("timestamp"), str))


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
