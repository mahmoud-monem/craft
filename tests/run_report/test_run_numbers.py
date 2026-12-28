import pytest
from run_report.dispatch import Role
from run_report.prices import Tokens
from run_report.run import Mode
from run_report.run_numbers import Cost, Sizes, Tasks, measure, reviews_by_unit
from run_report.timeline import Span, Timeline

from tests.run_report.builders import at, hours, make_dispatch, make_request, make_run

NO_SLEEP = Timeline()


def test_agents_that_overlap_count_once():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, span=hours(9, 12)),
        make_dispatch(Role.FIRST_REVIEW, span=hours(10, 13)),
        windows=[hours(9, 17)],
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.hours.total == 8.0
    assert numbers.hours.agents == 4.0
    assert numbers.hours.other == 4.0


def test_time_asleep_during_a_dispatch_is_not_agent_time():
    run = make_run(make_dispatch(Role.FIRST_BUILD, span=hours(9, 13)), windows=[hours(9, 17)])

    numbers = measure(run, Timeline([hours(10, 12)]), {})

    assert numbers.hours.asleep == 2.0
    assert numbers.hours.agents == 2.0
    assert numbers.hours.other == 4.0


def test_time_asleep_outside_the_windows_is_not_counted():
    run = make_run(windows=[hours(9, 11), hours(14, 16)])

    numbers = measure(run, Timeline([hours(10, 15)]), {})

    assert numbers.hours.asleep == 2.0
    assert numbers.hours.other == 2.0


def test_dispatch_that_outlasts_its_window_counts_only_inside_it():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, span=hours(9, 11)),
        make_dispatch(Role.OTHER, span=hours(10, 14)),
        windows=[hours(9, 11)],
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.hours.total == 2.0
    assert numbers.hours.agents == 2.0
    assert numbers.hours.other == 0.0


def test_sleep_outside_the_window_of_a_dispatch_that_outlasts_it_changes_nothing():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, span=hours(9, 11)),
        make_dispatch(Role.OTHER, span=hours(10, 14)),
        windows=[hours(9, 11)],
    )

    numbers = measure(run, Timeline([hours(12, 13)]), {})

    assert numbers.hours.agents == 2.0
    assert numbers.hours.asleep == 0.0


def test_waiting_while_an_agent_works_does_not_count():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, span=hours(9, 11)),
        windows=[hours(9, 17)],
        waiting=[hours(10, 14)],
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.hours.waiting == 3.0
    assert numbers.hours.other == 3.0


def test_waiting_outside_the_windows_is_not_counted():
    run = make_run(windows=[hours(9, 11), hours(14, 16)], waiting=[hours(10, 15)])

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.hours.waiting == 2.0
    assert numbers.hours.other == 2.0


def test_time_asleep_wholly_inside_a_wait_counts_as_waiting_only():
    run = make_run(windows=[hours(9, 17)], waiting=[hours(10, 14)])

    numbers = measure(run, Timeline([hours(11, 12)]), {})

    assert numbers.hours.waiting == 4.0
    assert numbers.hours.asleep == 0.0
    assert numbers.hours.other == 4.0


def test_sleep_across_the_edge_of_a_wait_is_asleep_only_outside_it():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, span=hours(9, 11)),
        windows=[hours(9, 17)],
        waiting=[hours(11, 14)],
    )

    numbers = measure(run, Timeline([hours(10, 12)]), {})

    assert numbers.hours.agents == 1.0
    assert numbers.hours.asleep == 1.0
    assert numbers.hours.waiting == 3.0
    assert numbers.hours.other == 3.0


def test_sleep_waiting_and_an_agent_in_one_hour_add_up_to_the_total():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, span=Span(at(9), at(9, 30))),
        windows=[hours(9, 10)],
        waiting=[Span(at(9, 15), at(9, 45))],
    )

    numbers = measure(run, Timeline([Span(at(9), at(9, 15))]), {})

    assert numbers.hours.total == 1.0
    assert numbers.hours.asleep == 0.25
    assert numbers.hours.agents == 0.25
    assert numbers.hours.waiting == 0.25
    assert numbers.hours.other == 0.25


def test_an_hour_with_a_wait_a_dispatch_and_sleep_counts_as_waiting():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, span=hours(9, 10)),
        windows=[hours(9, 10)],
        waiting=[hours(9, 10)],
    )

    numbers = measure(run, Timeline([hours(9, 10)]), {})

    assert numbers.hours.waiting == 1.0
    assert numbers.hours.agents == 0.0
    assert numbers.hours.asleep == 0.0
    assert numbers.hours.other == 0.0


def test_two_windows_add_up():
    run = make_run(windows=[hours(9, 11), hours(14, 17)])

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.hours.total == 5.0


def test_unknown_sleep_is_unknown_and_nothing_is_taken_off_for_it():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, span=hours(9, 11)),
        windows=[hours(9, 17)],
        waiting=[hours(11, 14)],
    )

    numbers = measure(run, None, {})

    assert numbers.hours.asleep is None
    assert numbers.hours.agents == 2.0
    assert numbers.hours.waiting == 3.0
    assert numbers.hours.other == 3.0


def test_cost_of_each_dispatch_goes_to_its_role_and_the_main_session_is_apart():
    one_dollar = make_request("claude-sonnet-5-6", input=500_000)
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, requests=[one_dollar, one_dollar]),
        make_dispatch(Role.FIRST_BUILD, requests=[one_dollar]),
        make_dispatch(Role.RE_REVIEW, requests=[one_dollar]),
        main_requests=[one_dollar, one_dollar, one_dollar, one_dollar],
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.cost.by_role[Role.FIRST_BUILD] == 3.0
    assert numbers.cost.by_role[Role.RE_REVIEW] == 1.0
    assert numbers.cost.main == 4.0


def test_role_without_a_dispatch_costs_nothing():
    run = make_run(make_dispatch(Role.FIRST_BUILD))

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.cost.by_role == {
        Role.FIRST_BUILD: 0.0,
        Role.FIX_ROUND: 0.0,
        Role.FIRST_REVIEW: 0.0,
        Role.RE_REVIEW: 0.0,
        Role.BRANCH_REVIEW: 0.0,
        Role.OTHER: 0.0,
    }


def test_tokens_of_unlisted_models_are_added_up_per_model():
    run = make_run(
        make_dispatch(
            Role.FIRST_BUILD,
            requests=[
                make_request("claude-unknown-1", input=10, output=1),
                make_request("claude-sonnet-5-6", input=500_000),
            ],
        ),
        main_requests=[make_request("claude-unknown-1", input=5, cache_read=7)],
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.cost.unpriced_tokens == {"claude-unknown-1": Tokens(15, 0, 0, 7, 1)}
    assert numbers.cost.by_role[Role.FIRST_BUILD] == 1.0


def test_cost_is_unknown_when_not_one_request_has_a_price():
    unpriced = make_request("claude-unknown-1", input=10)
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, requests=[unpriced]), main_requests=[unpriced]
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.cost.by_role[Role.FIRST_BUILD] is None
    assert numbers.cost.main is None


def test_task_is_counted_once_however_many_dispatches_it_has():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_REVIEW, task="1", verdict="approve"),
        make_dispatch(Role.FIRST_REVIEW, task="2", verdict="changes-required"),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.count == 2
    assert numbers.tasks.passed_first_review == 1


def test_only_the_earliest_first_review_of_a_task_decides_whether_it_passed():
    run = make_run(
        make_dispatch(Role.FIRST_REVIEW, task="1", span=hours(11, 12), verdict="approve"),
        make_dispatch(Role.FIRST_REVIEW, task="1", span=hours(9, 10), verdict="changes-required"),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.passed_first_review == 0


def test_task_whose_first_review_has_no_verdict_did_not_pass():
    run = make_run(make_dispatch(Role.FIRST_REVIEW, task="1", verdict=None))

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.count == 1
    assert numbers.tasks.passed_first_review == 0


def test_fix_rounds_are_the_re_reviews_of_tasks_that_have_a_verdict():
    run = make_run(
        make_dispatch(Role.FIRST_REVIEW, task="1", verdict="changes-required"),
        make_dispatch(Role.FIX_ROUND, task="1"),
        make_dispatch(Role.RE_REVIEW, task="1", verdict="changes-required"),
        make_dispatch(Role.RE_REVIEW, task="1", verdict="approve"),
        make_dispatch(Role.RE_REVIEW, task="1", verdict=None),
        make_dispatch(Role.RE_REVIEW, task=None, verdict="approve"),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.fix_rounds == 2


def test_second_reviewer_of_the_same_commits_is_not_another_fix_round():
    run = make_run(
        make_dispatch(
            Role.RE_REVIEW, task="1", commit_range="aaaaaaa..bbbbbbb", verdict="approve"
        ),
        make_dispatch(
            Role.RE_REVIEW, task="1", commit_range="aaaaaaa..bbbbbbb", verdict="approve"
        ),
        make_dispatch(Role.FIRST_BUILD, task="1"),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.fix_rounds == 1


@pytest.mark.parametrize(
    ("first", "second", "passed"),
    [
        ("approve", "changes-required", 0),
        ("approve", "approve", 1),
        (None, "approve", 1),
        (None, None, 0),
    ],
    ids=["second-wants-changes", "both-approve", "first-without-verdict", "no-verdict"],
)
def test_task_passed_when_every_verdict_on_its_first_commits_approves(first, second, passed):
    commits = "aaaaaaa..bbbbbbb"
    run = make_run(
        make_dispatch(
            Role.FIRST_REVIEW, task="1", span=hours(9, 10), commit_range=commits, verdict=first
        ),
        make_dispatch(
            Role.FIRST_REVIEW, task="1", span=hours(10, 11), commit_range=commits, verdict=second
        ),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.passed_first_review == passed


def test_re_reviews_of_different_commits_are_fix_rounds_of_their_own():
    run = make_run(
        make_dispatch(
            Role.RE_REVIEW, task="1", commit_range="aaaaaaa..bbbbbbb", verdict="approve"
        ),
        make_dispatch(
            Role.RE_REVIEW, task="1", commit_range="bbbbbbb..ccccccc", verdict="approve"
        ),
        make_dispatch(Role.FIRST_BUILD, task="1"),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.fix_rounds == 2


def test_part_is_counted_like_a_task_with_its_first_review_and_its_fix_rounds():
    run = make_run(
        make_dispatch(Role.FIRST_REVIEW, part="1", verdict="changes-required"),
        make_dispatch(Role.RE_REVIEW, part="1", verdict="approve"),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks == Tasks(
        count=1, reviewed=1, parts=None, passed_first_review=0, fix_rounds=1
    )


def test_two_reviewers_of_one_part_over_the_same_commits_give_one_review():
    built, fixed = "aaaaaaa..bbbbbbb", "bbbbbbb..ccccccc"
    run = make_run(
        make_dispatch(
            Role.FIRST_REVIEW, part="1", span=hours(9, 10), commit_range=built, verdict="approve"
        ),
        make_dispatch(
            Role.FIRST_REVIEW,
            part="1",
            span=hours(10, 11),
            commit_range=built,
            verdict="changes-required",
        ),
        make_dispatch(Role.RE_REVIEW, part="1", commit_range=fixed, verdict="approve"),
        make_dispatch(Role.RE_REVIEW, part="1", commit_range=fixed, verdict="approve"),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks == Tasks(
        count=1, reviewed=1, parts=None, passed_first_review=0, fix_rounds=1
    )


def test_parts_and_tasks_of_one_run_are_counted_together():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_REVIEW, task="1", verdict="approve"),
        make_dispatch(Role.FIRST_REVIEW, part="2", verdict="changes-required"),
        make_dispatch(Role.RE_REVIEW, part="2", verdict="approve"),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks == Tasks(
        count=2, reviewed=2, parts=None, passed_first_review=1, fix_rounds=1
    )


def test_part_and_task_with_the_same_number_are_kept_apart():
    commits = "aaaaaaa..bbbbbbb"
    run = make_run(
        make_dispatch(Role.FIRST_REVIEW, task="1", commit_range=commits, verdict="approve"),
        make_dispatch(
            Role.FIRST_REVIEW, part="1", commit_range=commits, verdict="changes-required"
        ),
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks == Tasks(
        count=2, reviewed=2, parts=None, passed_first_review=1, fix_rounds=0
    )


def test_size_of_a_part_is_read_under_the_part():
    run = make_run(
        make_dispatch(Role.FIRST_REVIEW, part="1"),
        make_dispatch(Role.FIRST_REVIEW, task="1"),
    )

    numbers = measure(run, NO_SLEEP, {"part 1": 900, "1": 100})

    assert numbers.sizes == Sizes(total=1000, median=500, above_cap=1, missing=0)


def test_median_of_an_odd_number_of_sizes_is_the_middle_one():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_BUILD, task="2"),
        make_dispatch(Role.FIRST_BUILD, task="3"),
    )

    numbers = measure(run, NO_SLEEP, {"1": 900, "2": 100, "3": 200})

    assert numbers.sizes.median == 200


def test_median_is_unknown_when_every_size_is_missing():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_BUILD, task="2"),
    )

    numbers = measure(run, NO_SLEEP, {"1": None})

    assert numbers.sizes.median is None


def test_median_of_an_even_number_of_sizes_is_between_the_middle_two():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_BUILD, task="2"),
    )

    numbers = measure(run, NO_SLEEP, {"1": 100, "2": 201})

    assert numbers.sizes.median == 150.5


def test_task_of_300_lines_is_not_above_the_cap_and_one_of_301_is():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_BUILD, task="2"),
    )

    numbers = measure(run, NO_SLEEP, {"1": 300, "2": 301})

    assert numbers.sizes.above_cap == 1


def test_tasks_without_a_size_are_counted_as_missing():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_BUILD, task="2"),
        make_dispatch(Role.FIRST_BUILD, task="3"),
    )

    numbers = measure(run, NO_SLEEP, {"1": 100, "2": None})

    assert numbers.sizes.missing == 2
    assert numbers.sizes.median == 100


def test_run_without_tasks_has_no_tasks_and_no_median():
    run = make_run(make_dispatch(Role.BRANCH_REVIEW))

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks == Tasks(
        count=0, reviewed=0, parts=None, passed_first_review=0, fix_rounds=0
    )
    assert numbers.sizes == Sizes(total=None, median=None, above_cap=0, missing=0)


def test_period_of_one_window_is_that_window():
    run = make_run(windows=[hours(9, 11)])

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.period == hours(9, 11)


def test_period_runs_from_the_first_start_to_the_last_end_of_any_window():
    run = make_run(windows=[hours(14, 17), hours(9, 11)])

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.period == hours(9, 17)


def test_number_of_tasks_above_the_cap_is_unknown_when_every_size_is_missing():
    run = make_run(make_dispatch(Role.FIRST_BUILD, task="1"))

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.sizes.above_cap is None


def test_total_cost_adds_the_main_session_and_every_role():
    by_role = {Role.FIRST_BUILD: 2.0, Role.FIRST_REVIEW: 1.5}
    cost = Cost(by_role=by_role, main=4.0, unpriced_tokens={})

    assert cost.total == 7.5


def test_total_cost_adds_the_known_parts_when_another_is_unknown():
    cost = Cost(by_role={Role.FIRST_BUILD: None}, main=4.0, unpriced_tokens={})

    assert cost.total == 4.0


def test_total_cost_is_unknown_when_a_part_is_unknown_and_the_rest_cost_nothing():
    cost = Cost(by_role={Role.FIRST_BUILD: None}, main=0.0, unpriced_tokens={})

    assert cost.total is None


@pytest.mark.parametrize("mode", list(Mode), ids=[mode.name.lower() for mode in Mode])
def test_numbers_name_the_mode_of_the_run(mode):
    run = make_run(mode=mode)

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.mode is mode


def test_subagent_run_counts_its_units_and_those_with_a_review_and_has_no_parts():
    run = make_run(
        make_dispatch(Role.FIRST_REVIEW, task="1", verdict="approve"),
        make_dispatch(Role.FIRST_BUILD, task="2"),
    )

    numbers = measure(run, NO_SLEEP, {}, frozenset({"1", "2", "3"}))

    assert numbers.tasks == Tasks(
        count=2, reviewed=1, parts=None, passed_first_review=1, fix_rounds=0
    )


@pytest.mark.parametrize("mode", [Mode.NATIVE, Mode.BOTH], ids=["native", "both"])
def test_run_with_native_tasks_counts_its_ticked_tasks(mode):
    run = make_run(make_dispatch(Role.FIRST_REVIEW, part="1", verdict="approve"), mode=mode)

    numbers = measure(run, NO_SLEEP, {}, frozenset({"1", "2", "3"}))

    assert numbers.tasks.count == 3


@pytest.mark.parametrize(
    ("reviewed_parts", "parts"),
    [((), 0), (("1",), 1), (("1", "2"), 2)],
    ids=["no-review-yet", "one-part", "two-parts"],
)
def test_native_run_counts_its_reviewed_parts(reviewed_parts, parts):
    run = make_run(
        *(make_dispatch(Role.FIRST_REVIEW, part=part) for part in reviewed_parts),
        mode=Mode.NATIVE,
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.parts == parts


def test_run_with_builders_and_a_native_start_keeps_its_parts_and_tasks_apart():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_REVIEW, task="1", verdict="approve"),
        make_dispatch(Role.FIRST_BUILD, task="2"),
        make_dispatch(Role.FIRST_REVIEW, part="2", verdict="approve"),
        mode=Mode.BOTH,
    )

    numbers = measure(run, NO_SLEEP, {}, frozenset({"1", "2", "3", "4"}))

    assert numbers.tasks == Tasks(
        count=4, reviewed=2, parts=1, passed_first_review=2, fix_rounds=0
    )


def test_branch_review_of_a_native_run_without_a_part_review_reviews_its_only_part():
    run = make_run(make_dispatch(Role.BRANCH_REVIEW, verdict="approve"), mode=Mode.NATIVE)

    numbers = measure(run, NO_SLEEP, {"part 1": 900}, frozenset({"1", "2"}))

    assert numbers.tasks == Tasks(
        count=2, reviewed=1, parts=1, passed_first_review=1, fix_rounds=0
    )
    assert numbers.sizes.median == 900


def test_later_branch_review_of_other_commits_is_a_fix_round_of_the_only_part():
    run = make_run(
        make_dispatch(
            Role.BRANCH_REVIEW,
            span=hours(11, 12),
            commit_range="bbbbbbb..ccccccc",
            verdict="approve",
        ),
        make_dispatch(
            Role.BRANCH_REVIEW,
            span=hours(9, 10),
            commit_range="aaaaaaa..bbbbbbb",
            verdict="changes-required",
        ),
        mode=Mode.NATIVE,
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks == Tasks(
        count=0, reviewed=1, parts=1, passed_first_review=0, fix_rounds=1
    )
    assert reviews_by_unit(run)["part 1"].block.commit_range == "aaaaaaa..bbbbbbb"


def test_second_branch_reviewer_of_the_same_commits_is_no_fix_round_of_the_only_part():
    commits = "aaaaaaa..bbbbbbb"
    run = make_run(
        make_dispatch(Role.BRANCH_REVIEW, commit_range=commits, verdict="approve"),
        make_dispatch(Role.BRANCH_REVIEW, commit_range=commits, verdict="approve"),
        mode=Mode.NATIVE,
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks == Tasks(
        count=0, reviewed=1, parts=1, passed_first_review=1, fix_rounds=0
    )


@pytest.mark.parametrize("mode", [Mode.NATIVE, Mode.BOTH], ids=["native", "both"])
def test_branch_review_of_a_run_with_a_part_review_does_not_count(mode):
    run = make_run(
        make_dispatch(Role.FIRST_REVIEW, part="1", verdict="approve"),
        make_dispatch(Role.BRANCH_REVIEW, commit_range="aaaaaaa..ccccccc", verdict="approve"),
        make_dispatch(Role.BRANCH_REVIEW, commit_range="ccccccc..ddddddd", verdict="approve"),
        mode=mode,
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks == Tasks(
        count=0, reviewed=1, parts=1, passed_first_review=1, fix_rounds=0
    )


@pytest.mark.parametrize("mode", [Mode.SUBAGENTS, Mode.BOTH], ids=["subagents", "both"])
def test_branch_review_of_a_run_with_builders_reviews_no_part(mode):
    run = make_run(make_dispatch(Role.BRANCH_REVIEW, verdict="approve"), mode=mode)

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.reviewed == 0


def test_branch_review_of_the_only_part_still_costs_as_a_branch_review():
    one_dollar = make_request("claude-sonnet-5-6", input=500_000)
    run = make_run(
        make_dispatch(Role.BRANCH_REVIEW, requests=[one_dollar]), mode=Mode.NATIVE
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.cost.by_role[Role.BRANCH_REVIEW] == 1.0
    assert numbers.cost.by_role[Role.FIRST_REVIEW] == 0.0


def test_native_run_without_a_ticked_task_has_no_tasks():
    run = make_run(make_dispatch(Role.FIRST_REVIEW, part="1"), mode=Mode.NATIVE)

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.count == 0


def test_later_branch_review_without_a_commit_range_is_a_fix_round_of_the_only_part():
    run = make_run(
        make_dispatch(Role.BRANCH_REVIEW, span=hours(9, 10), verdict="approve"),
        make_dispatch(Role.BRANCH_REVIEW, span=hours(11, 12), verdict="approve"),
        mode=Mode.NATIVE,
    )

    numbers = measure(run, NO_SLEEP, {})

    assert numbers.tasks.fix_rounds == 1


@pytest.mark.parametrize(
    ("added_lines", "total"),
    [({"1": 100, "2": 201}, 301), ({"1": 100, "2": None}, None), ({}, None)],
    ids=["all-known", "one-missing", "none-known"],
)
def test_added_lines_in_all_are_unknown_unless_every_size_is_known(added_lines, total):
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_BUILD, task="2"),
    )

    numbers = measure(run, NO_SLEEP, added_lines)

    assert numbers.sizes.total == total


@pytest.mark.parametrize("mode", [Mode.NATIVE, Mode.BOTH], ids=["native", "both"])
def test_tasks_above_the_cap_are_unknown_when_a_unit_may_be_a_part(mode):
    run = make_run(make_dispatch(Role.FIRST_REVIEW, part="1"), mode=mode)

    numbers = measure(run, NO_SLEEP, {"part 1": 900})

    assert numbers.sizes == Sizes(total=900, median=900, above_cap=None, missing=0)


def test_run_of_unknown_mode_is_counted_like_one_of_subagents():
    run = make_run(
        make_dispatch(Role.FIRST_REVIEW, task="1", verdict="approve"),
        make_dispatch(Role.FIRST_REVIEW, task="2", verdict="changes-required"),
        mode=None,
    )

    numbers = measure(run, NO_SLEEP, {"1": 100, "2": 301}, frozenset({"1", "2", "3"}))

    assert numbers.mode is None
    assert numbers.tasks == Tasks(
        count=2, reviewed=2, parts=None, passed_first_review=1, fix_rounds=0
    )
    assert numbers.sizes == Sizes(total=401, median=200.5, above_cap=1, missing=0)


def test_task_of_a_run_in_both_modes_that_no_one_reviewed_is_not_a_missing_size():
    run = make_run(
        make_dispatch(Role.FIRST_BUILD, task="1"),
        make_dispatch(Role.FIRST_REVIEW, part="2"),
        mode=Mode.BOTH,
    )

    numbers = measure(run, NO_SLEEP, {"part 2": 900}, frozenset({"1", "2"}))

    assert numbers.sizes == Sizes(total=900, median=900, above_cap=None, missing=0)
