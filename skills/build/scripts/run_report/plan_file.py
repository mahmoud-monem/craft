from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from .records import NumbersNotAvailable

_NATIVE_MODE = "Mode: native"
# Written so that `git log -G` reads it as Python does. Git also sees the carriage return of a
# Windows line ending, which Python drops when it reads the file.
TICKED_HEADING = "^### Task ([0-9]+[a-z]?) .*`\\[x]`[ \t\r]*$"
_TICKED = re.compile(TICKED_HEADING)
# A further backtick on the line makes the backticks inline code, not a fence.
_FENCE = re.compile(r"\s*(`{3,}(?!.*`)|~{3,})")


@dataclass(frozen=True)
class PlanFile:
    """What a plan says about its run."""

    native_starts: tuple[datetime, ...]
    ticked_tasks: frozenset[str]
    read_failure: str | None = None  # why the file says nothing about the run

    @classmethod
    def of(cls, path: Path) -> PlanFile:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            # Safe: a report of a run in subagent mode needs only the path of the plan, and
            # the caller refuses a native run with this reason.
            reason = f"cannot read {path.name}: {exc.strerror}"
            return cls(native_starts=(), ticked_tasks=frozenset(), read_failure=reason)
        lines = tuple(_lines_outside_code(text))
        starts = tuple(_start_time(line) for line in lines if line.startswith(_NATIVE_MODE))
        ticked = frozenset(match[1] for match in map(_TICKED.match, lines) if match)
        return cls(native_starts=starts, ticked_tasks=ticked)


def native_start_line(start: datetime) -> str:
    """The plan's line for this start, as a native session writes it."""
    return f"{_NATIVE_MODE} since {start.astimezone(UTC):%Y-%m-%dT%H:%M:%SZ}"


def _lines_outside_code(text: str) -> Iterator[str]:
    """Yield the lines that no fenced code block holds, which may quote a plan."""
    fence = ""
    for line in text.splitlines():
        marker = _FENCE.match(line)
        if not fence:
            if marker:
                fence = marker[1]
            else:
                yield line
        # Closed by the same character, at least as often, with nothing behind it.
        elif marker and marker[1].startswith(fence) and not line[marker.end() :].strip():
            fence = ""


def _start_time(line: str) -> datetime:
    try:
        at = datetime.fromisoformat(line.removeprefix(f"{_NATIVE_MODE} since ").rstrip())
    except ValueError as exc:
        raise _unreadable_start(line) from exc
    # The transcripts are searched for this very text, so no other form of the time will do.
    if native_start_line(at) != line.rstrip():
        raise _unreadable_start(line)
    return at


def _unreadable_start(line: str) -> NumbersNotAvailable:
    form = "YYYY-MM-DDTHH:MM:SSZ"
    return NumbersNotAvailable(f"the time in the plan line is not in the form {form}: {line}")
