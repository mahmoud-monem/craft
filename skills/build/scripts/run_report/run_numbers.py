from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, replace
from datetime import date
from statistics import median

from .dispatch import Role
from .prices import LIST_PRICES, Request, Tokens
from .run import APPROVE, Dispatch, Mode, Run, has_native_tasks
from .timeline import Span, Timeline

SIZE_CAP = 300
_ONLY_PART = "1"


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
    reviewed: int
    parts: int | None
    passed_first_review: int
    fix_rounds: int


@dataclass(frozen=True)
class Sizes:
    total: int | None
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
    mode: Mode | None

    @property
    def days(self) -> tuple[date, date]:
        """The first and the last day of the run, in the computer's local time."""
        return self.period.start.astimezone().date(), self.period.end.astimezone().date()


def measure(
    run: Run,
    asleep: Timeline | None,
    added_lines: Mapping[str, int | None],
    ticked_tasks: AbstractSet[str] = frozenset(),
) -> RunNumbers:
    dispatches = _with_review_of_only_part(run)
    reviews = _first_reviews(dispatches)
    native = has_native_tasks(run.mode)
    native_ticks = ticked_tasks if native else None
    # Only a review gives a size, and a task of a native run has none of its own.
    sized = [unit for unit, review in reviews.items() if review] if native else reviews
    # The limit is one for tasks, and in a native run a unit may be a part.
    cap = None if native else SIZE_CAP
    return RunNumbers(
        period=run.period,
        hours=_hours(run, asleep),
        cost=_cost(run),
        tasks=_tasks(dispatches, reviews, native_ticks),
        sizes=_sizes(sized, added_lines, cap),
        mode=run.mode,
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


def reviews_by_unit(run: Run) -> dict[str, Dispatch | None]:
    """Map each task or part of the run to its earliest first review, None while it has none."""
    return _first_reviews(_with_review_of_only_part(run))


def _with_review_of_only_part(run: Run) -> tuple[Dispatch, ...]:
    """The dispatches of the run, with the branch review of a native run without a part
    review as the review of its only part, which gets none of its own."""
    if run.mode is not Mode.NATIVE or any(dispatch.block.part for dispatch in run.dispatches):
        return run.dispatches
    branch_reviews = [
        dispatch for dispatch in run.dispatches if dispatch.block.role is Role.BRANCH_REVIEW
    ]
    earliest = min(branch_reviews, key=lambda review: review.span.start, default=None)
    return tuple(
        _as_review_of_only_part(dispatch, earliest)
        if earliest and dispatch.block.role is Role.BRANCH_REVIEW
        else dispatch
        for dispatch in run.dispatches
    )


def _as_review_of_only_part(branch_review: Dispatch, earliest: Dispatch) -> Dispatch:
    """A reviewer of the same commits as the earliest one shares the first review; a review
    of other commits looks at fixes."""
    same_commits = branch_review is earliest or (
        branch_review.block.commit_range is not None
        and branch_review.block.commit_range == earliest.block.commit_range
    )
    role = Role.FIRST_REVIEW if same_commits else Role.RE_REVIEW
    block = replace(branch_review.block, role=role, part=_ONLY_PART)
    return replace(branch_review, block=block)


def _first_reviews(dispatches: Iterable[Dispatch]) -> dict[str, Dispatch | None]:
    first_reviews: dict[str, list[Dispatch]] = {}
    for dispatch in dispatches:
        unit = dispatch.block.unit
        if unit and dispatch.block.role in (Role.FIRST_BUILD, Role.FIRST_REVIEW):
            reviews = first_reviews.setdefault(unit, [])
            if dispatch.block.role is Role.FIRST_REVIEW:
                reviews.append(dispatch)
    return {
        unit: min(reviews, key=lambda review: review.span.start, default=None)
        for unit, reviews in first_reviews.items()
    }


def _tasks(
    dispatches: Collection[Dispatch],
    reviews: Mapping[str, Dispatch | None],
    native_ticks: AbstractSet[str] | None,
) -> Tasks:
    """In a run with native tasks a unit may be a part, so there the ticks count the tasks."""
    fix_rounds = {
        _review_of(dispatch)
        for dispatch in dispatches
        if dispatch.block.role is Role.RE_REVIEW
        and dispatch.block.unit in reviews
        and dispatch.verdict is not None
    }
    return Tasks(
        count=len(reviews) if native_ticks is None else len(native_ticks),
        reviewed=sum(review is not None for review in reviews.values()),
        parts=None
        if native_ticks is None
        else sum(review is not None and bool(review.block.part) for review in reviews.values()),
        passed_first_review=sum(
            review is not None and _approved(review, dispatches)
            for review in reviews.values()
        ),
        fix_rounds=len(fix_rounds),
    )


def _review_of(dispatch: Dispatch) -> tuple[str | None, Role, str | int]:
    """Equal for the reviewers who share one review, because a second one completes the
    first over the same commits. A dispatch without a commit range stands alone."""
    block = dispatch.block
    return block.unit, block.role, block.commit_range or id(dispatch)


def _approved(review: Dispatch, dispatches: Collection[Dispatch]) -> bool:
    """Say whether every verdict of this review approves, and there is one."""
    verdicts = {
        dispatch.verdict
        for dispatch in dispatches
        if _review_of(dispatch) == _review_of(review)
    }
    return verdicts - {None} == {APPROVE}


def _sizes(
    units: Collection[str], added_lines: Mapping[str, int | None], cap: int | None
) -> Sizes:
    known = [lines for unit in units if (lines := added_lines.get(unit)) is not None]
    missing = len(units) - len(known)
    none_known = missing > 0 and not known
    return Sizes(
        total=sum(known) if known and not missing else None,
        median=median(known) if known else None,
        above_cap=None
        if cap is None or none_known
        else sum(lines > cap for lines in known),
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
