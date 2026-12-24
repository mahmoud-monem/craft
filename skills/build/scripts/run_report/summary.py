from __future__ import annotations

from .dispatch import Role
from .prices import LIST_PRICES
from .run_numbers import SIZE_CAP, Cost, Hours, RunNumbers, Sizes, Tasks, Title

_UNKNOWN = "unknown"
_ROLE_LABELS = {
    Role.FIRST_BUILD: "builds",
    Role.FIX_ROUND: "fixes",
    Role.FIRST_REVIEW: "reviews",
    Role.RE_REVIEW: "re-reviews",
    Role.BRANCH_REVIEW: "branch",
    Role.OTHER: "other",
}


def render(title: Title, numbers: RunNumbers) -> str:
    first_day, last_day = numbers.days
    return "\n".join(
        (
            f"Run: {title.plan} ({title.repository}), {first_day} to {last_day}",
            _time_line(numbers.hours),
            _cost_line(numbers.cost),
            _tasks_line(numbers.tasks),
            _size_line(numbers.sizes),
        )
    )


def _time_line(hours: Hours) -> str:
    line = (
        f"Time: {hours.total:.1f} h in all; agents {hours.agents:.1f},"
        f" asleep {_known(hours.asleep, '.1f')}, waiting {hours.waiting:.1f},"
        f" other {hours.other:.1f}"
    )
    return f"{line}; times may include sleep" if hours.asleep is None else line


def _cost_line(cost: Cost) -> str:
    parts = [f"main {_known(cost.main, '.0f')}"]
    parts += [
        f"{label} {_known(cost.by_role[role], '.0f')}" for role, label in _ROLE_LABELS.items()
    ]
    total = _total_cost(cost)
    amount = _UNKNOWN if total is None else f"${total:.0f}"
    line = f"Cost: {amount} at list prices of {LIST_PRICES.read_on}; {', '.join(parts)}"
    if not cost.unpriced_tokens:
        return line
    missing = ", ".join(
        f"{model} ({_counted(tokens.all_input + tokens.output, 'token')})"
        for model, tokens in sorted(cost.unpriced_tokens.items())
    )
    return f"{line}; cost missing for {missing}"


def _total_cost(cost: Cost) -> float | None:
    """Unknown when a part is unknown and the others hold no cost at all."""
    parts = (cost.main, *cost.by_role.values())
    known = [part for part in parts if part is not None]
    if None in parts and not any(known):
        return None
    return sum(known, 0.0)


def _tasks_line(tasks: Tasks) -> str:
    owner = "its" if tasks.passed_first_review == 1 else "their"
    return (
        f"Tasks: {tasks.count}; {tasks.passed_first_review} passed {owner} first review;"
        f" {_counted(tasks.fix_rounds, 'fix round')}"
    )


def _size_line(sizes: Sizes) -> str:
    line = f"Size: {_median_and_cap(sizes)}"
    if not sizes.missing:
        return line
    return f"{line}; {_counted(sizes.missing, 'task')} without a size"


def _median_and_cap(sizes: Sizes) -> str:
    if sizes.median is None:
        median = f"median {_UNKNOWN}"
    else:
        lines = f"{sizes.median:.1f}".removesuffix(".0")
        median = f"median {lines} added line{_plural_ending(sizes.median)}"
    if sizes.above_cap is None:
        return f"{median}; tasks above {SIZE_CAP} {_UNKNOWN}"
    return f"{median}; {_counted(sizes.above_cap, 'task')} above {SIZE_CAP}"


def _known(number: float | None, number_format: str) -> str:
    return _UNKNOWN if number is None else format(number, number_format)


def _counted(count: int, noun: str) -> str:
    return f"{count} {noun}{_plural_ending(count)}"


def _plural_ending(count: float) -> str:
    return "" if count == 1 else "s"
