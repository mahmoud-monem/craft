from __future__ import annotations

from dataclasses import dataclass

from .dispatch import DispatchBlock
from .prices import Request
from .timeline import Span

APPROVE = "approve"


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

    @property
    def period(self) -> Span:
        """From the start of the first window to the end of the last one."""
        return Span(
            min(window.start for window in self.windows),
            max(window.end for window in self.windows),
        )
