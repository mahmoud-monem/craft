from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from statistics import median

from .dispatch import Role
from .prices import LIST_PRICES, Request, Tokens
from .run import APPROVE, Dispatch, Run
from .timeline import Span, Timeline

SIZE_CAP = 300


@dataclass(frozen=True)
class Title:
    """Names a run; the two together identify it."""

    repository: str
    plan: str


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

    @property
    def total(self) -> float | None:
        """Unknown when a part is unknown and the others hold no cost at all."""
        parts = (self.main, *self.by_role.values())
        known = [part for part in parts if part is not None]
        if None in parts and not any(known):
            return None
        return sum(known, 0.0)


@dataclass(frozen=True)
class Tasks:
    count: int
    passed_first_review: int
    fix_rounds: int


@dataclass(frozen=True)
class Sizes:
    median: float | None
    above_cap: int | None
    missing: int


@dataclass(frozen=True)
class RunNumbers:
    period: Span
    hours: Hours
    cost: Cost
    tasks: Tasks
    sizes: Sizes

    @property
    def days(self) -> tuple[date, date]:
        """The first and the last day of the run, in the computer's local time."""
        return self.period.start.astimezone().date(), self.period.end.astimezone().date()


def measure(
    run: Run, asleep: Timeline | None, added_lines: Mapping[str, int | None]
) -> RunNumbers:
    reviews_by_task = first_reviews(run.dispatches)
    return RunNumbers(
        period=run.period,
        hours=_hours(run, asleep),
        cost=_cost(run),
        tasks=_tasks(run.dispatches, reviews_by_task),
        sizes=_sizes(reviews_by_task, added_lines),
    )


def _hours(run: Run, asleep: Timeline | None) -> Hours:
    run_time = Timeline(run.windows)
    slept = run_time.overlap(asleep if asleep is not None else Timeline())
    dispatched = Timeline(dispatch.span for dispatch in run.dispatches)
    agents = run_time.overlap(dispatched).minus(slept)
    waiting = run_time.overlap(Timeline(run.waiting)).minus(agents)
    slept_outside_waits = slept.minus(waiting)
    return Hours(
        total=run_time.hours,
        agents=agents.hours,
        asleep=None if asleep is None else slept_outside_waits.hours,
        waiting=waiting.hours,
        other=run_time.minus(agents).minus(waiting).minus(slept_outside_waits).hours,
    )


def first_reviews(dispatches: Iterable[Dispatch]) -> dict[str, Dispatch | None]:
    """Map each task of the run to its earliest first review, None while it has none."""
    reviews_by_task: dict[str, list[Dispatch]] = {}
    for dispatch in dispatches:
        task = dispatch.block.task
        if task and dispatch.block.role in (Role.FIRST_BUILD, Role.FIRST_REVIEW):
            reviews = reviews_by_task.setdefault(task, [])
            if dispatch.block.role is Role.FIRST_REVIEW:
                reviews.append(dispatch)
    return {
        task: min(reviews, key=lambda review: review.span.start, default=None)
        for task, reviews in reviews_by_task.items()
    }


def _tasks(
    dispatches: Collection[Dispatch], reviews_by_task: Mapping[str, Dispatch | None]
) -> Tasks:
    fix_rounds = {
        _review_of(dispatch)
        for dispatch in dispatches
        if dispatch.block.role is Role.RE_REVIEW
        and dispatch.block.task in reviews_by_task
        and dispatch.verdict is not None
    }
    return Tasks(
        count=len(reviews_by_task),
        passed_first_review=sum(
            review is not None and _approved(review, dispatches)
            for review in reviews_by_task.values()
        ),
        fix_rounds=len(fix_rounds),
    )


def _review_of(dispatch: Dispatch) -> tuple[str | None, Role, str | int]:
    """Equal for the reviewers who share one review, because a second one completes the
    first over the same commits. A dispatch without a commit range stands alone."""
    block = dispatch.block
    return block.task, block.role, block.commit_range or id(dispatch)


def _approved(review: Dispatch, dispatches: Collection[Dispatch]) -> bool:
    """Say whether every verdict of this review approves, and there is one."""
    verdicts = {
        dispatch.verdict
        for dispatch in dispatches
        if _review_of(dispatch) == _review_of(review)
    }
    return verdicts - {None} == {APPROVE}


def _sizes(tasks: Collection[str], added_lines: Mapping[str, int | None]) -> Sizes:
    known = [lines for task in tasks if (lines := added_lines.get(task)) is not None]
    missing = len(tasks) - len(known)
    none_known = missing > 0 and not known
    return Sizes(
        median=median(known) if known else None,
        above_cap=None if none_known else sum(lines > SIZE_CAP for lines in known),
        missing=missing,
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
