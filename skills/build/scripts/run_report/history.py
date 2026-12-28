from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .prices import LIST_PRICES
from .run_numbers import Cost, RunNumbers, Title

_Entry = dict[str, Any]  # one line of the history, as JSON


class HistoryFile:
    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def record(self, title: Title, numbers: RunNumbers) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        others: list[bytes] = []
        earlier: _Entry = {}
        for line in self._lines():
            entry = _entry_of(line, title)
            if entry is None:
                others.append(line)
            else:
                earlier = entry
        latest = _with_what_was_known(_entry(title, numbers), earlier)
        self._replace_with(b"".join((*others, f"{json.dumps(latest)}\n".encode())))

    def _replace_with(self, content: bytes) -> None:
        """All at once, so that a failure cannot leave half a history."""
        handle, name = tempfile.mkstemp(dir=self._path.parent, suffix=".tmp")
        temporary = Path(name)
        try:
            with os.fdopen(handle, "wb") as file:
                file.write(content)
            temporary.replace(self._path)
        finally:
            temporary.unlink(missing_ok=True)

    def _lines(self) -> list[bytes]:
        """Each with its line break, also a last one that was cut off."""
        if not self._path.exists():
            return []
        lines = self._path.read_bytes().splitlines(keepends=True)
        return [line if line.endswith((b"\n", b"\r")) else line + b"\n" for line in lines]


def _entry_of(line: bytes, title: Title) -> _Entry | None:
    """None for a line of another run, or one that cannot be read, which therefore stays."""
    try:
        entry = json.loads(line)
    except ValueError:
        return None
    match entry:
        case {"repository": title.repository, "plan": title.plan}:
            return entry
    return None


def _with_what_was_known(entry: _Entry, earlier: _Entry) -> _Entry:
    """The new line of a run, with the numbers of its earlier line that are lost by now:
    the sleep log goes back only some days, and a size needs the task's worktree."""
    match earlier.get("hours"):
        case {"total": total} as hours if total == entry["hours"]["total"]:
            pass
        case _:
            return entry  # the run has grown since, so its earlier numbers are not its own
    if entry["hours"]["asleep"] is None and hours.get("asleep") is not None:
        entry = {**entry, "hours": hours}
    match earlier.get("sizes"):
        case {"missing": int(missing)} as sizes if entry["sizes"]["missing"] > missing:
            # A line of an earlier version has no total.
            entry = {**entry, "sizes": {"total": None, **sizes}}
    return entry


def _entry(title: Title, numbers: RunNumbers) -> _Entry:
    first_day, last_day = numbers.days
    return {
        **asdict(title),
        "first_day": first_day.isoformat(),
        "last_day": last_day.isoformat(),
        "mode": None if numbers.mode is None else numbers.mode.name.lower(),
        "hours": asdict(numbers.hours),
        "cost": _cost_entry(numbers.cost),
        "tasks": asdict(numbers.tasks),
        "sizes": asdict(numbers.sizes),
    }


def _cost_entry(cost: Cost) -> dict[str, object]:
    return {
        "prices_read_on": LIST_PRICES.read_on.isoformat(),
        "main": cost.main,
        "by_role": {role.name.lower(): amount for role, amount in cost.by_role.items()},
        "unpriced_tokens": {
            model: asdict(tokens) for model, tokens in cost.unpriced_tokens.items()
        },
    }
