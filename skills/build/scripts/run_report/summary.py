from __future__ import annotations

from .dispatch import Role
from .prices import LIST_PRICES
from .run import Mode, has_native_tasks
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
_MODE_NAMES = {
    Mode.SUBAGENTS: "subagents",
    Mode.NATIVE: "native",
    Mode.BOTH: "both modes",
    None: "mode unknown",
}


def render(title: Title, numbers: RunNumbers) -> str:
    first_day, last_day = numbers.days
    return "\n".join(
        (
            (
                f"Run: {title.plan} ({title.repository}), {first_day} to {last_day},"
                f" {_MODE_NAMES[numbers.mode]}"
            ),
            _time_line(numbers.hours),
            _cost_line(numbers.cost),
            _tasks_line(numbers.mode, numbers.tasks),
            _size_line(numbers.mode, numbers.sizes),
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
    amount = _UNKNOWN if cost.total is None else f"${cost.total:.0f}"
    line = f"Cost: {amount} at list prices of {LIST_PRICES.read_on}; {', '.join(parts)}"
    if not cost.unpriced_tokens:
        return line
    missing = ", ".join(
        f"{model} ({_counted(tokens.all_input + tokens.output, 'token')})"
        for model, tokens in sorted(cost.unpriced_tokens.items())
    )
    return f"{line}; cost missing for {missing}"


def _tasks_line(mode: Mode | None, tasks: Tasks) -> str:
    return f"Tasks: {_tasks_and_reviews(mode, tasks)}; {_counted(tasks.fix_rounds, 'fix round')}"


def _tasks_and_reviews(mode: Mode | None, tasks: Tasks) -> str:
    passed = tasks.passed_first_review
    owner = "its" if passed == 1 else "their"
    match mode:
        case Mode.SUBAGENTS | None:
            return f"{tasks.count}; {passed} passed {owner} first review"
        case Mode.NATIVE:
            return (
                f"{tasks.count}; {_counted(tasks.parts, 'part')} reviewed,"
                f" {passed} passed {owner} first review"
            )
        case Mode.BOTH:
            return (
                f"{tasks.count}; {_counted(tasks.parts, 'part')} and"
                f" {_counted(tasks.reviewed - tasks.parts, 'task')} reviewed,"
                f" {passed} passed {owner} first review"
            )


def _size_line(mode: Mode | None, sizes: Sizes) -> str:
    if has_native_tasks(mode):
        per_unit, unit = f"median {_median(sizes)} per review", "review"
    else:
        per_unit, unit = _median_and_cap(sizes), "task"
    line = f"Size: {_total(sizes)} in all; {per_unit}"
    if not sizes.missing:
        return line
    return f"{line}; {_counted(sizes.missing, unit)} without a size"


def _total(sizes: Sizes) -> str:
    if sizes.total is None:
        return f"{_UNKNOWN} added lines"
    return _counted(sizes.total, "added line")


def _median(sizes: Sizes) -> str:
    return _UNKNOWN if sizes.median is None else f"{sizes.median:.1f}".removesuffix(".0")


def _median_and_cap(sizes: Sizes) -> str:
    median = f"median {_median(sizes)}"
    if sizes.median is not None:
        median = f"{median} added line{_plural_ending(sizes.median)}"
    if sizes.above_cap is None:
        return f"{median}; tasks above {SIZE_CAP} {_UNKNOWN}"
    return f"{median}; {_counted(sizes.above_cap, 'task')} above {SIZE_CAP}"


def _known(number: float | None, number_format: str) -> str:
    return _UNKNOWN if number is None else format(number, number_format)


def _counted(count: int, noun: str) -> str:
    return f"{count} {noun}{_plural_ending(count)}"


def _plural_ending(count: float) -> str:
    return "" if count == 1 else "s"
