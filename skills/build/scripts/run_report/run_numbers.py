from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from statistics import median

from .dispatch import Role
from .prices import LIST_PRICES, Request, Tokens
from .run import APPROVE, Dispatch, Run
from .timeline import Timeline

SIZE_CAP = 300


@dataclass(frozen=True)
class Hours:
    total: float
    agents: float
    asleep: float | None
    waiting: float
    other: float


@dataclass(frozen=True)
class Cost:
    by_role: Mapping[Role, float | None]
    main: float | None
    unpriced_tokens: Mapping[str, Tokens]


@dataclass(frozen=True)
class Tasks:
    count: int
    passed_first_review: int
    fix_rounds: int


@dataclass(frozen=True)
class Sizes:
    median: float | None
    above_cap: int
    missing: int


@dataclass(frozen=True)
class RunNumbers:
    hours: Hours
    cost: Cost
    tasks: Tasks
    sizes: Sizes


def measure(
    run: Run, asleep: Timeline | None, added_lines: Mapping[str, int | None]
) -> RunNumbers:
    reviews_by_task = _first_reviews_by_task(run.dispatches)
    return RunNumbers(
        hours=_hours(run, asleep),
        cost=_cost(run),
        tasks=_tasks(run.dispatches, reviews_by_task),
        sizes=_sizes(reviews_by_task, added_lines),
    )


def _hours(run: Run, asleep: Timeline | None) -> Hours:
    run_time = Timeline(run.windows)
    slept = _overlap(asleep if asleep is not None else Timeline(), run_time)
    dispatched = Timeline(dispatch.span for dispatch in run.dispatches)
    agents = _overlap(dispatched, run_time).minus(slept)
    waiting = _overlap(Timeline(run.waiting), run_time).minus(slept).minus(agents)
    return Hours(
        total=run_time.hours,
        agents=agents.hours,
        asleep=None if asleep is None else slept.hours,
        waiting=waiting.hours,
        other=run_time.minus(slept).minus(agents).minus(waiting).hours,
    )


def _overlap(timeline: Timeline, other: Timeline) -> Timeline:
    return timeline.minus(timeline.minus(other))


def _first_reviews_by_task(dispatches: Iterable[Dispatch]) -> dict[str, list[Dispatch]]:
    """Map each task of the run to its first reviews; a task may have none yet."""
    reviews_by_task: dict[str, list[Dispatch]] = {}
    for dispatch in dispatches:
        task = dispatch.block.task
        if task and dispatch.block.role in (Role.FIRST_BUILD, Role.FIRST_REVIEW):
            reviews = reviews_by_task.setdefault(task, [])
            if dispatch.block.role is Role.FIRST_REVIEW:
                reviews.append(dispatch)
    return reviews_by_task


def _tasks(
    dispatches: Iterable[Dispatch], reviews_by_task: Mapping[str, Sequence[Dispatch]]
) -> Tasks:
    return Tasks(
        count=len(reviews_by_task),
        passed_first_review=sum(_passed(reviews) for reviews in reviews_by_task.values()),
        fix_rounds=sum(
            dispatch.block.role is Role.RE_REVIEW
            and dispatch.block.task in reviews_by_task
            and dispatch.verdict is not None
            for dispatch in dispatches
        ),
    )


def _passed(first_reviews: Sequence[Dispatch]) -> bool:
    if not first_reviews:
        return False
    return min(first_reviews, key=lambda review: review.span.start).verdict == APPROVE


def _sizes(tasks: Collection[str], added_lines: Mapping[str, int | None]) -> Sizes:
    known = [lines for task in tasks if (lines := added_lines.get(task)) is not None]
    return Sizes(
        median=median(known) if known else None,
        above_cap=sum(lines > SIZE_CAP for lines in known),
        missing=len(tasks) - len(known),
    )


def _cost(run: Run) -> Cost:
    requests_by_role: dict[Role, list[Request]] = {role: [] for role in Role}
    for dispatch in run.dispatches:
        requests_by_role[dispatch.block.role].extend(dispatch.requests)
    every_request = list(run.main_requests)
    for dispatch in run.dispatches:
        every_request.extend(dispatch.requests)
    return Cost(
        by_role={role: _total_cost(requests) for role, requests in requests_by_role.items()},
        main=_total_cost(run.main_requests),
        unpriced_tokens=_unpriced_tokens(every_request),
    )


def _total_cost(requests: Iterable[Request]) -> float | None:
    """Add up the priced requests; unknown when there are requests and none has a price."""
    costs = [LIST_PRICES.cost_of(request) for request in requests]
    priced = [cost for cost in costs if cost is not None]
    if costs and not priced:
        return None
    return sum(priced, 0.0)


def _unpriced_tokens(requests: Iterable[Request]) -> dict[str, Tokens]:
    totals: dict[str, Tokens] = {}
    for request in requests:
        if LIST_PRICES.cost_of(request) is None:
            earlier = totals.get(request.model)
            totals[request.model] = request.tokens if earlier is None else earlier + request.tokens
    return totals
