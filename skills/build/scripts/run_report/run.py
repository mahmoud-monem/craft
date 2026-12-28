from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from .dispatch import DispatchBlock
from .prices import Request
from .timeline import Span

APPROVE = "approve"


class Mode(Enum):
    """Who built the tasks of a run: builders, its own sessions, or first one, then the other."""

    SUBAGENTS = auto()
    NATIVE = auto()
    BOTH = auto()


@dataclass(frozen=True)
class Dispatch:
    block: DispatchBlock
    span: Span
    requests: tuple[Request, ...]
    verdict: str | None


@dataclass(frozen=True)
class Run:
    windows: tuple[Span, ...]
    dispatches: tuple[Dispatch, ...]
    main_requests: tuple[Request, ...]
    waiting: tuple[Span, ...]
    mode: Mode

    @property
    def period(self) -> Span:
        """From the start of the first window to the end of the last one."""
        return Span(
            min(window.start for window in self.windows),
            max(window.end for window in self.windows),
        )
