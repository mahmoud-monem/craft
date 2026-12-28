from datetime import datetime

from run_report.dispatch import Role
from run_report.prices import Tokens
from run_report.run import Mode
from run_report.run_numbers import Cost, Hours, RunNumbers, Sizes, Tasks, Title
from run_report.summary import render
from run_report.timeline import Span

TITLE = Title(repository="shop", plan="checkout")


def make_numbers(**changes: object) -> RunNumbers:
    numbers = {
        "period": Span(datetime(2026, 12, 20, 9), datetime(2026, 12, 22, 17)),
        "hours": Hours(total=49.0, agents=20.0, asleep=14.4, waiting=12.8, other=1.8),
        "cost": Cost(
            by_role={
                Role.FIRST_BUILD: 51.2,
                Role.FIX_ROUND: 44.0,
                Role.FIRST_REVIEW: 23.0,
                Role.RE_REVIEW: 29.0,
                Role.BRANCH_REVIEW: 13.0,
                Role.OTHER: 2.0,
            },
            main=72.0,
            unpriced_tokens={},
        ),
        "tasks": Tasks(
            count=23, reviewed=23, parts=None, passed_first_review=5, fix_rounds=32
        ),
        "sizes": Sizes(total=3100, median=597, above_cap=17, missing=0),
        "mode": Mode.SUBAGENTS,
    }
    return RunNumbers(**{**numbers, **changes})


def test_full_set_of_numbers_is_five_lines():
    summary = render(TITLE, make_numbers())

    assert summary == (
        "Run: checkout (shop), 2026-12-20 to 2026-12-22\n"
        "Time: 49.0 h in all; agents 20.0, asleep 14.4, waiting 12.8, other 1.8\n"
        "Cost: $234 at list prices of 2026-12-24; main 72, builds 51, fixes 44, reviews 23,"
        " re-reviews 29, branch 13, other 2\n"
        "Tasks: 23; 5 passed their first review; 32 fix rounds\n"
        "Size: median 597 added lines; 17 tasks above 300"
    )


def test_run_within_one_day_names_that_day_twice():
    period = Span(datetime(2026, 12, 24, 9), datetime(2026, 12, 24, 17))

    summary = render(TITLE, make_numbers(period=period))

    assert summary.splitlines()[0] == "Run: checkout (shop), 2026-12-24 to 2026-12-24"


def test_one_task_is_written_in_the_singular():
    numbers = make_numbers(
        tasks=Tasks(count=1, reviewed=1, parts=None, passed_first_review=1, fix_rounds=1),
        sizes=Sizes(total=1, median=1, above_cap=1, missing=0),
    )

    summary = render(TITLE, numbers)

    assert summary.splitlines()[3:] == [
        "Tasks: 1; 1 passed its first review; 1 fix round",
        "Size: median 1 added line; 1 task above 300",
    ]


def test_unknown_time_asleep_says_that_the_times_may_include_sleep():
    hours = Hours(total=8.0, agents=2.0, asleep=None, waiting=3.0, other=3.0)

    summary = render(TITLE, make_numbers(hours=hours))

    assert summary.splitlines()[1] == (
        "Time: 8.0 h in all; agents 2.0, asleep unknown, waiting 3.0, other 3.0;"
        " times may include sleep"
    )


def test_unknown_cost_of_a_part_reads_unknown_and_the_total_adds_the_rest():
    cost = Cost(
        by_role={**make_numbers().cost.by_role, Role.FIRST_BUILD: None},
        main=None,
        unpriced_tokens={},
    )

    summary = render(TITLE, make_numbers(cost=cost))

    assert summary.splitlines()[2] == (
        "Cost: $111 at list prices of 2026-12-24; main unknown, builds unknown, fixes 44,"
        " reviews 23, re-reviews 29, branch 13, other 2"
    )


def test_total_cost_is_unknown_when_no_request_has_a_price():
    cost = Cost(
        by_role={**{role: 0.0 for role in Role}, Role.FIRST_BUILD: None},
        main=None,
        unpriced_tokens={},
    )

    summary = render(TITLE, make_numbers(cost=cost))

    assert summary.splitlines()[2].startswith("Cost: unknown at list prices of 2026-12-24;")


def test_models_without_a_price_are_named_with_their_tokens():
    cost = Cost(
        by_role=make_numbers().cost.by_role,
        main=72.0,
        unpriced_tokens={
            "claude-new-2": Tokens(0, 0, 0, 0, 1),
            "claude-new-1": Tokens(1, 2, 3, 4, 5),
        },
    )

    summary = render(TITLE, make_numbers(cost=cost))

    assert summary.splitlines()[2].endswith(
        "other 2; cost missing for claude-new-1 (15 tokens), claude-new-2 (1 token)"
    )


def test_tasks_without_a_size_are_named_with_their_count():
    sizes = Sizes(total=None, median=120.5, above_cap=0, missing=2)

    summary = render(TITLE, make_numbers(sizes=sizes))

    assert summary.splitlines()[4] == (
        "Size: median 120.5 added lines; 0 tasks above 300; 2 tasks without a size"
    )


def test_sizes_that_are_all_missing_read_unknown_and_not_zero():
    sizes = Sizes(total=None, median=None, above_cap=None, missing=2)

    summary = render(TITLE, make_numbers(sizes=sizes))

    assert summary.splitlines()[4] == (
        "Size: median unknown; tasks above 300 unknown; 2 tasks without a size"
    )
