from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from run_report.dispatch import DispatchBlock, Role
from run_report.prices import Request, Tokens
from run_report.run import Dispatch, Mode, Run
from run_report.timeline import Span


def make_request(
    model: str = "claude-sonnet-5-6",
    *,
    input: int = 0,
    cache_write_5m: int = 0,
    cache_write_1h: int = 0,
    cache_read: int = 0,
    output: int = 0,
) -> Request:
    tokens = Tokens(input, cache_write_5m, cache_write_1h, cache_read, output)
    return Request(model, tokens)


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 24, hour, minute)


def hours(start: int, end: int) -> Span:
    return Span(at(start), at(end))


def make_dispatch(
    role: Role,
    *,
    task: str | None = None,
    span: Span | None = None,
    requests: Sequence[Request] = (),
    verdict: str | None = None,
    commit_range: str | None = None,
    part: str | None = None,
) -> Dispatch:
    block = DispatchBlock(
        plan=Path("/work/plan.md"),
        role=role,
        task=task,
        workdir=None,
        commit_range=commit_range,
        part=part,
    )
    return Dispatch(block, span or hours(9, 10), tuple(requests), verdict)


def make_run(
    *dispatches: Dispatch,
    windows: Sequence[Span] = (),
    main_requests: Sequence[Request] = (),
    waiting: Sequence[Span] = (),
    mode: Mode | None = Mode.SUBAGENTS,
) -> Run:
    return Run(
        windows=tuple(windows) or (hours(9, 17),),
        dispatches=dispatches,
        main_requests=tuple(main_requests),
        waiting=tuple(waiting),
        mode=mode,
    )
