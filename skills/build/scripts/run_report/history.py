from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

from .prices import LIST_PRICES
from .run_numbers import Cost, RunNumbers, Title


class HistoryFile:
    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def record(self, title: Title, numbers: RunNumbers) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        lines = [line for line in self._lines() if not _is_of(line, title)]
        self._replace_with(b"".join((*lines, _line(title, numbers))))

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


def _is_of(line: bytes, title: Title) -> bool:
    """False for a line that cannot be read, which therefore stays."""
    try:
        entry = json.loads(line)
    except ValueError:
        return False
    match entry:
        case {"repository": title.repository, "plan": title.plan}:
            return True
    return False


def _line(title: Title, numbers: RunNumbers) -> bytes:
    first_day, last_day = numbers.days
    entry = {
        **asdict(title),
        "first_day": first_day.isoformat(),
        "last_day": last_day.isoformat(),
        "hours": asdict(numbers.hours),
        "cost": _cost_entry(numbers.cost),
        "tasks": asdict(numbers.tasks),
        "sizes": asdict(numbers.sizes),
    }
    return f"{json.dumps(entry)}\n".encode()


def _cost_entry(cost: Cost) -> dict[str, object]:
    return {
        "prices_read_on": LIST_PRICES.read_on.isoformat(),
        "main": cost.main,
        "by_role": {role.name.lower(): amount for role, amount in cost.by_role.items()},
        "unpriced_tokens": {
            model: asdict(tokens) for model, tokens in cost.unpriced_tokens.items()
        },
    }
