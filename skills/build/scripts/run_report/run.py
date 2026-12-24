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
