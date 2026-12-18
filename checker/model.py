from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from checker.repo import Repo


@dataclass(frozen=True)
class Violation:
    path: Path
    line: int | None
    rule: str
    message: str


class Check(Protocol):
    name: str

    def run(self, repo: Repo) -> list[Violation]: ...
