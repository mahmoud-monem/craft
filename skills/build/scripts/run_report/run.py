from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum, auto

from .dispatch import DispatchBlock, Role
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


def has_builder(dispatches: Iterable[Dispatch]) -> bool:
    builders = (Role.FIRST_BUILD, Role.FIX_ROUND)
    return any(dispatch.block.role in builders for dispatch in dispatches)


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

    @property
    def shows_native_work(self) -> bool:
        """Say whether the dispatches alone show that a session built: one of them reviewed
        a part, or none of them was a builder."""
        reviewed_a_part = any(dispatch.block.part for dispatch in self.dispatches)
        return reviewed_a_part or not has_builder(self.dispatches)
