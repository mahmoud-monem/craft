from __future__ import annotations

import re
import subprocess
from collections.abc import Iterable, Iterator
from datetime import datetime

from .timeline import Span, Timeline

_DATED_LINE = re.compile(
    r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{4}) ([^\t\n]*?) *\t", re.MULTILINE
)
_TIME_FORMAT = "%Y-%m-%d %H:%M:%S %z"


def read_sleep_log() -> str | None:
    try:
        done = subprocess.run(
            ["pmset", "-g", "log"],
            capture_output=True,
            check=True,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return done.stdout


def asleep_during(log: str, span: Span) -> Timeline | None:
    """None when the log does not reach back to the start of the span."""
    lines = list(_dated_lines(log))
    if not lines or lines[0][0] > span.start:
        return None
    return Timeline(_sleeps(lines, open_until=span.end)).within(span)


def _dated_lines(log: str) -> Iterator[tuple[datetime, str]]:
    """Yield the time and the kind of each line that has both."""
    for stamp, kind in _DATED_LINE.findall(log):
        yield datetime.strptime(stamp, _TIME_FORMAT), kind


def _sleeps(lines: Iterable[tuple[datetime, str]], open_until: datetime) -> Iterator[Span]:
    since = None
    for at, kind in lines:
        if kind == "Sleep":
            since = since or at
        # A DarkWake does not end a sleep: agents do not work in it. A Start of the power
        # daemon does: the Mac lost power or restarted, and no Wake follows.
        elif kind in ("Wake", "Start") and since:
            yield Span(since, at)
            since = None
    if since and since < open_until:
        yield Span(since, open_until)
