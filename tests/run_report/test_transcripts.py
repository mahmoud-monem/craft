from datetime import datetime
from pathlib import Path

import pytest
from run_report.dispatch import Role
from run_report.prices import Request, Tokens
from run_report.run import Mode
from run_report.timeline import Span
from run_report.transcripts import NumbersNotAvailable, TranscriptStore

from tests.run_report.session_files import (
    PLAN,
    assistant,
    dispatched,
    moment,
    text,
    turn_ended,
    user,
    write_session,
    wrote_start,
)


def run_of(config_folder: Path, plan: str = PLAN, starts=(), ticks=()):
    return TranscriptStore(config_folder).run_of(Path(plan), starts, ticks)


def reviewed_part(part: str, start: datetime, end: datetime) -> list[dict]:
    return dispatched(start, end, role="reviewer", part=part, reply="VERDICT: approve")


def lacking(record: dict, field: str) -> dict:
    """A copy of the record without the field at this path, such as "message.model"."""
    key, _, rest = field.partition(".")
    if rest:
        return {**record, key: lacking(record[key], rest)}
    return {name: value for name, value in record.items() if name != key}


def test_session_gives_the_span_requests_and_verdict_of_each_dispatch(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {
            "a": dispatched(moment(9), moment(10), output=10),
            "b": dispatched(
                moment(10), moment(11), role="reviewer", reply="VERDICT: changes-required"
            ),
            "c": dispatched(
                moment(12), moment(13), role="reviewer", findings="x", reply="VERDICT: approve"
            ),
        },
    )

    run = run_of(tmp_path)

    assert [(d.block.role, d.span, d.verdict) for d in run.dispatches] == [
        (Role.FIRST_BUILD, Span(moment(9), moment(10)), None),
        (Role.FIRST_REVIEW, Span(moment(10), moment(11)), "changes-required"),
        (Role.RE_REVIEW, Span(moment(12), moment(13)), "approve"),
    ]
    assert run.dispatches[0].requests == (Request("claude-sonnet-5-6", Tokens(2, 3, 4, 5, 10)),)
    assert run.windows == (Span(moment(9), moment(13)),)


def test_records_of_one_message_are_one_request(tmp_path):
    prompt, _ = dispatched(moment(9), moment(10))
    first = assistant(moment(9, 1), text("a"), message_id="m1")
    second = assistant(moment(9, 2), text("b"), message_id="m1")
    write_session(tmp_path, "s1", {"a": [prompt, first, second]})

    run = run_of(tmp_path)

    assert len(run.dispatches[0].requests) == 1


def test_message_that_claude_code_made_up_is_not_a_request(tmp_path):
    prompt, reply = dispatched(moment(9), moment(10))
    error = assistant(moment(10, 1), text("API Error"), model="<synthetic>")
    write_session(tmp_path, "s1", {"a": [prompt, reply, error]})

    run = run_of(tmp_path)

    assert [request.model for request in run.dispatches[0].requests] == ["claude-sonnet-5-6"]


def test_broken_line_in_the_middle_is_skipped(tmp_path):
    prompt, reply = dispatched(moment(9), moment(10))
    write_session(tmp_path, "s1", {"a": [prompt, "not JSON", reply]})

    run = run_of(tmp_path)

    assert run.dispatches[0].span == Span(moment(9), moment(10))
    assert len(run.dispatches[0].requests) == 1


def test_line_that_holds_json_but_no_object_is_skipped(tmp_path):
    prompt, reply = dispatched(moment(9), moment(10))
    write_session(tmp_path, "s1", {"a": [prompt, "null", "[1]", reply]}, records=["7"])

    run = run_of(tmp_path)

    assert run.dispatches[0].span == Span(moment(9), moment(10))


def test_subagent_file_cut_off_in_its_last_line_keeps_what_came_before(tmp_path):
    prompt, reply = dispatched(moment(9), moment(10))
    cut_off = '{"type": "assistant", "timestamp": "2026-12-24T11:'
    write_session(tmp_path, "s1", {"a": [prompt, reply, cut_off]})

    run = run_of(tmp_path)

    assert run.dispatches[0].span == Span(moment(9), moment(10))


def test_main_requests_are_those_between_the_first_and_last_dispatch(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(10), moment(11))},
        records=[
            {"type": "mode"},
            assistant(moment(9, 59), output=1),
            assistant(moment(10), output=2),
            assistant(moment(11), output=3),
            assistant(moment(11, 1), output=4),
        ],
    )

    run = run_of(tmp_path)

    assert [request.tokens.output for request in run.main_requests] == [2, 3]


def test_session_with_two_plans_keeps_only_its_own_dispatches(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {
            "a": dispatched(moment(9), moment(10)),
            "b": dispatched(moment(11), moment(12), plan="/work/docs/dev/other/plan.md"),
        },
    )

    run = run_of(tmp_path)

    assert [dispatch.block.plan for dispatch in run.dispatches] == [Path(PLAN)]
    assert run.windows == (Span(moment(9), moment(10)),)


def test_plan_review_before_a_run_is_not_part_of_it(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {
            "review": dispatched(moment(8), moment(8, 10), role="plan-reviewer"),
            "build": dispatched(moment(11), moment(12)),
        },
    )

    run = run_of(tmp_path)

    assert run.windows == (Span(moment(11), moment(12)),)
    assert [dispatch.block.role for dispatch in run.dispatches] == [Role.FIRST_BUILD]


def test_session_with_only_a_plan_review_adds_nothing_to_the_run(tmp_path):
    write_session(
        tmp_path, "s1", {"a": dispatched(moment(8), moment(8, 10), role="plan-reviewer")}
    )
    write_session(tmp_path, "s2", {"b": dispatched(moment(11), moment(12))})

    run = run_of(tmp_path)

    assert run.windows == (Span(moment(11), moment(12)),)
    assert [dispatch.block.role for dispatch in run.dispatches] == [Role.FIRST_BUILD]


def test_plan_that_only_a_plan_review_names_has_no_run(tmp_path):
    write_session(
        tmp_path, "s1", {"a": dispatched(moment(8), moment(8, 10), role="plan-reviewer")}
    )

    with pytest.raises(NumbersNotAvailable, match="^no dispatch names this plan$"):
        run_of(tmp_path)


def test_review_of_another_plan_inside_a_run_is_not_part_of_it(tmp_path):
    other = "/work/docs/dev/other/plan.md"
    write_session(
        tmp_path,
        "s1",
        {
            "a": dispatched(moment(9), moment(10)),
            "review": dispatched(moment(10), moment(11), role="plan-reviewer", plan=other),
            "b": dispatched(moment(11), moment(12), task="2"),
        },
    )

    run = run_of(tmp_path)

    assert [dispatch.block.task for dispatch in run.dispatches] == ["1", "2"]


def test_record_of_another_shape_in_a_plan_review_leaves_the_numbers_of_the_run(tmp_path):
    prompt, reply = dispatched(moment(8), moment(8, 10), role="plan-reviewer")
    write_session(
        tmp_path,
        "s1",
        {
            "review": [prompt, lacking(reply, "message.usage")],
            "build": dispatched(moment(11), moment(12)),
        },
    )

    run = run_of(tmp_path)

    assert run.windows == (Span(moment(11), moment(12)),)


def test_dispatch_without_a_plan_belongs_to_the_run_only_when_it_starts_inside_it(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {
            "a": dispatched(moment(9), moment(10)),
            "b": dispatched(moment(12), moment(13)),
            "inside": dispatched(moment(11), moment(14), plan=None),
            "before": dispatched(moment(8), moment(9, 30), plan=None),
            "after": dispatched(moment(13, 1), moment(14), plan=None),
        },
    )

    run = run_of(tmp_path)

    others = [dispatch for dispatch in run.dispatches if dispatch.block.role is Role.OTHER]
    assert [dispatch.span for dispatch in others] == [Span(moment(11), moment(14))]
    assert run.windows == (Span(moment(9), moment(13)),)


def test_prompt_that_is_a_list_of_blocks_is_read_from_its_text(tmp_path):
    prompt, reply = dispatched(moment(9, 30), moment(10), role="reviewer")
    result = {"type": "tool_result", "tool_use_id": "t1", "content": "forked"}
    prompt["message"]["content"] = [result, text(prompt["message"]["content"])]
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12)), "listed": [prompt, reply]},
    )

    run = run_of(tmp_path)

    assert [dispatch.block.role for dispatch in run.dispatches] == [
        Role.FIRST_BUILD,
        Role.FIRST_REVIEW,
    ]


def test_forked_agent_that_starts_with_a_reply_takes_its_prompt_from_the_user(tmp_path):
    read = {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": PLAN}}
    result = {"type": "tool_result", "tool_use_id": "t1", "content": "the plan"}
    fork = [
        {"type": "fork-context-ref"},
        assistant(moment(9, 30), read),
        user(moment(9, 31), [result, text("report on it")]),
    ]
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(12)), "fork": fork})

    run = run_of(tmp_path)

    assert [dispatch.block.role for dispatch in run.dispatches] == [Role.FIRST_BUILD, Role.OTHER]


def test_question_waits_from_its_call_to_its_answer(tmp_path):
    question = {"type": "tool_use", "id": "q1", "name": "AskUserQuestion", "input": {}}
    answer = {"type": "tool_result", "tool_use_id": "q1", "content": "yes"}
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[assistant(moment(10), question), user(moment(10, 10), [answer])],
    )

    run = run_of(tmp_path)

    assert run.waiting == (Span(moment(10), moment(10, 10)),)


def test_prompt_typed_after_the_turn_ended_was_waited_for(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[turn_ended(moment(10)), user(moment(10, 20), "go", origin={"kind": "human"})],
    )

    run = run_of(tmp_path)

    assert run.waiting == (Span(moment(10), moment(10, 20)),)


def test_turn_that_ended_while_an_agent_ran_was_not_waiting(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[
            turn_ended(moment(10), pendingBackgroundAgentCount=1),
            user(moment(10, 20), "go", origin={"kind": "human"}),
        ],
    )

    run = run_of(tmp_path)

    assert run.waiting == ()


def test_finished_agent_that_woke_the_session_was_not_waiting_for_the_user(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[
            turn_ended(moment(10)),
            user(moment(10, 20), "done", origin={"kind": "task-notification"}),
        ],
    )

    run = run_of(tmp_path)

    assert run.waiting == ()


@pytest.mark.parametrize(
    "between",
    [
        user(moment(10, 5), "This session is being continued", isCompactSummary=True),
        user(moment(10, 5), "<local-command-stdout></local-command-stdout>", isMeta=True),
    ],
    ids=["compaction-summary", "local-command"],
)
def test_record_of_the_session_itself_does_not_end_a_wait_for_a_prompt(tmp_path, between):
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[
            turn_ended(moment(10)),
            between,
            user(moment(10, 20), "go", origin={"kind": "human"}),
        ],
    )

    run = run_of(tmp_path)

    assert run.waiting == (Span(moment(10), moment(10, 20)),)


def test_finished_agent_ends_the_turn_wait_before_the_next_prompt(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[
            turn_ended(moment(10)),
            user(moment(10, 5), "done", origin={"kind": "task-notification"}),
            user(moment(10, 20), "go", origin={"kind": "human"}),
        ],
    )

    run = run_of(tmp_path)

    assert run.waiting == ()


def test_reply_after_the_turn_ended_cancels_the_wait(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[
            turn_ended(moment(10)),
            assistant(moment(10, 5), text("still working")),
            user(moment(10, 20), "go", origin={"kind": "human"}),
        ],
    )

    run = run_of(tmp_path)

    assert run.waiting == ()


def test_missing_projects_folder_is_reported_without_its_path(tmp_path):
    with pytest.raises(NumbersNotAvailable, match="^no transcripts in config$"):
        run_of(tmp_path / "config")


def test_plan_that_no_dispatch_names_is_reported(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10), plan="/work/other.md")})

    with pytest.raises(NumbersNotAvailable, match="^no dispatch names this plan$"):
        run_of(tmp_path)


@pytest.mark.parametrize(
    "reply",
    [
        {"type": "assistant", "timestamp": "2026-12-24T10:00:00Z", "message": {"id": "m1"}},
        {
            "type": "assistant",
            "timestamp": "2026-12-24T10:00:00Z",
            "message": {"id": "m1", "model": "m", "usage": {"tokens": 3}},
        },
    ],
    ids=["no-usage", "other-usage"],
)
def test_dispatches_without_readable_usage_are_an_unknown_format(tmp_path, reply):
    prompt, _ = dispatched(moment(9), moment(10))
    write_session(tmp_path, "s1", {"a": [prompt, reply]})

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


def test_dispatches_without_timestamps_are_an_unknown_format(tmp_path):
    prompt, reply = dispatched(moment(9), moment(10))
    del prompt["timestamp"], reply["timestamp"]
    write_session(tmp_path, "s1", {"a": [prompt, reply]})

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


def test_one_usage_without_a_count_among_complete_ones_is_an_unknown_format(tmp_path):
    prompt, reply = dispatched(moment(9), moment(10))
    odd = assistant(moment(9, 30), text("a"))
    del odd["message"]["usage"]["cache_creation"]
    write_session(tmp_path, "s1", {"a": [prompt, odd, reply]})

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


@pytest.mark.parametrize(
    "record",
    [
        lacking(assistant(moment(9, 30)), "type"),
        lacking(user(moment(9, 30), "x"), "timestamp"),
        lacking(user(moment(9, 30), "x"), "message"),
        lacking(user(moment(9, 30), "x"), "message.content"),
        lacking(assistant(moment(9, 30)), "message.id"),
        lacking(assistant(moment(9, 30)), "message.model"),
        lacking(assistant(moment(9, 30)), "message.content"),
        lacking(assistant(moment(9, 30)), "message.usage"),
        assistant(moment(9, 30), output="1"),
        assistant(moment(9, 30), {}),
        assistant(moment(9, 30), {"type": "text"}),
        assistant(moment(9, 30), {"type": "tool_use", "name": "Read"}),
        assistant(moment(9, 30), {"type": "tool_use", "id": "t1"}),
        user(moment(9, 30), [{"type": "tool_result"}]),
        {**user(moment(9, 30), "x"), "timestamp": 1766568600},
        {**user(moment(9, 30), "x"), "timestamp": "24.12.2026 09:30"},
        {**user(moment(9, 30), "x"), "timestamp": "2026-12-24T09:30:00"},
    ],
    ids=[
        "no-type",
        "no-timestamp",
        "no-message",
        "no-user-content",
        "no-message-id",
        "no-model",
        "no-reply-content",
        "no-usage",
        "count-as-text",
        "block-without-type",
        "text-without-words",
        "call-without-id",
        "call-without-name",
        "result-without-call-id",
        "time-as-number",
        "time-in-another-form",
        "time-without-zone",
    ],
)
def test_one_record_of_another_shape_among_complete_ones_is_an_unknown_format(tmp_path, record):
    prompt, reply = dispatched(moment(9), moment(10))
    write_session(tmp_path, "s1", {"a": [prompt, record, reply]})

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


@pytest.mark.parametrize(
    "record",
    [
        lacking(turn_ended(moment(10)), "timestamp"),
        user(moment(10), "go", origin="human"),
        {**user(moment(10), "x"), "timestamp": "2026-12-24T10:00:00"},
        {**user(moment(10), "x"), "timestamp": 1766570400},
        lacking(user(moment(10), "x"), "timestamp"),
    ],
    ids=[
        "turn-end-without-time",
        "origin-as-text",
        "time-without-zone",
        "time-as-number",
        "message-without-time",
    ],
)
def test_record_of_another_shape_in_the_session_file_is_an_unknown_format(tmp_path, record):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(12))}, records=[record])

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


@pytest.mark.parametrize(
    "odd",
    [
        lacking(assistant(moment(8, 59)), "message.usage"),
        lacking(assistant(moment(12, 1)), "message.usage"),
        lacking(assistant(moment(22)), "type"),
        lacking(assistant(moment(22)), "message"),
        user(moment(22), "go", origin="human"),
    ],
    ids=["just-before", "just-after", "no-type", "no-message", "origin-as-text"],
)
def test_record_of_another_shape_outside_the_run_leaves_its_numbers(tmp_path, odd):
    inside = assistant(moment(10), output=7)
    write_session(
        tmp_path, "s1", {"a": dispatched(moment(9), moment(12))}, records=[inside, odd]
    )

    run = run_of(tmp_path)

    assert [request.tokens.output for request in run.main_requests] == [7]


@pytest.mark.parametrize("at", [moment(9), moment(12)], ids=["at-start", "at-end"])
def test_record_of_another_shape_at_an_edge_of_the_run_is_an_unknown_format(tmp_path, at):
    odd = lacking(assistant(at), "message.usage")
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(12))}, records=[odd])

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


def test_question_answered_after_the_last_dispatch_is_still_a_wait(tmp_path):
    question = {"type": "tool_use", "id": "q1", "name": "AskUserQuestion", "input": {}}
    answer = {"type": "tool_result", "tool_use_id": "q1", "content": "yes"}
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[assistant(moment(11), question), user(moment(13), [answer])],
    )

    run = run_of(tmp_path)

    assert run.waiting == (Span(moment(11), moment(13)),)


def test_dispatch_whose_prompt_has_another_shape_is_not_left_out(tmp_path):
    prompt, reply = dispatched(moment(12), moment(13))
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(10)), "b": [lacking(prompt, "message"), reply]},
    )

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


_PROMPT, _REPLY = dispatched(moment(9), moment(10))


@pytest.mark.parametrize(
    "records",
    [
        [lacking(_PROMPT, "type"), _REPLY],
        [lacking(_PROMPT, "type"), _REPLY, user(moment(10), "go on")],
        [lacking(_PROMPT, "message"), assistant(moment(10), text(f"I read {PLAN}"))],
        [user(moment(9), [{"type": "text", "value": f"PLAN: {PLAN}"}]), _REPLY],
    ],
    ids=["no-type", "no-type-before-a-later-message", "no-message", "text-under-another-key"],
)
def test_only_dispatch_with_a_prompt_that_cannot_be_read_is_an_unknown_format(tmp_path, records):
    write_session(tmp_path, "s1", {"a": records})

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


def test_session_whose_prompt_cannot_be_read_is_not_left_out(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10))})
    write_session(tmp_path, "s2", {"b": [lacking(_PROMPT, "type"), _REPLY]})

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


def test_record_of_another_shape_in_a_dispatch_of_another_plan_is_ignored(tmp_path):
    prompt, reply = dispatched(moment(11), moment(12), plan="/work/docs/dev/other/plan.md")
    odd = lacking(assistant(moment(11, 30)), "message.usage")
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(10)), "b": [prompt, odd, reply]},
    )

    run = run_of(tmp_path)

    assert len(run.dispatches) == 1


def test_record_without_a_timestamp_does_not_stretch_a_dispatch(tmp_path):
    prompt, reply = dispatched(moment(9), moment(10))
    write_session(tmp_path, "s1", {"a": [{"type": "fork-context-ref"}, prompt, reply]})

    run = run_of(tmp_path)

    assert run.dispatches[0].span == Span(moment(9), moment(10))


def test_verdict_is_the_last_verdict_line_of_the_last_reply_with_text(tmp_path):
    prompt, _ = dispatched(moment(9), moment(10), role="reviewer")
    earlier = assistant(moment(9, 1), text("VERDICT: approve"))
    report = assistant(moment(9, 2), text("VERDICT: approve\nVERDICT: changes-required"))
    silent = assistant(moment(9, 3), {"type": "thinking"}, text(" "))
    write_session(tmp_path, "s1", {"a": [prompt, earlier, report, silent]})

    run = run_of(tmp_path)

    assert run.dispatches[0].verdict == "changes-required"


def test_two_sessions_of_one_plan_add_up(tmp_path):
    first = {"a": dispatched(moment(9), moment(10))}
    second = {"b": dispatched(moment(14), moment(15))}
    write_session(tmp_path, "s1", first, records=[assistant(moment(9, 30))])
    write_session(tmp_path, "s2", second, records=[assistant(moment(14, 30))])

    run = run_of(tmp_path)

    assert len(run.dispatches) == 2
    assert len(run.main_requests) == 2
    assert run.windows == (Span(moment(9), moment(10)), Span(moment(14), moment(15)))


def test_dispatch_and_reply_that_a_second_session_copied_count_once(tmp_path):
    copied = {"a": dispatched(moment(9), moment(10))}
    write_session(tmp_path, "s1", copied, records=[assistant(moment(9, 30))])
    write_session(tmp_path, "s2", copied, records=[assistant(moment(9, 30))])

    run = run_of(tmp_path)

    assert len(run.dispatches) == 1
    assert len(run.main_requests) == 1


@pytest.fixture
def linked_repository(tmp_path, monkeypatch):
    """A session of a plan in a repository that a symbolic link also reaches."""
    real = tmp_path / "repository"
    (real / "feature").mkdir(parents=True)
    (tmp_path / "link").symlink_to(real)
    plan = str(real.resolve() / "feature" / "plan.md")
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10), plan=plan)})
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_plan_is_found_by_a_relative_path(linked_repository):
    run = run_of(linked_repository, "repository/feature/plan.md")

    assert len(run.dispatches) == 1


def test_plan_is_found_through_a_symbolic_link(linked_repository):
    run = run_of(linked_repository, "link/feature/plan.md")

    assert len(run.dispatches) == 1


def test_dispatch_that_named_the_plan_through_a_symbolic_link_is_found(tmp_path):
    real = tmp_path / "repository"
    (real / "feature").mkdir(parents=True)
    (tmp_path / "link").symlink_to(real)
    linked = str(tmp_path / "link" / "feature" / "plan.md")
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10), plan=linked)})

    run = run_of(tmp_path, str(real / "feature" / "plan.md"))

    assert len(run.dispatches) == 1


def test_file_that_cannot_be_read_is_reported_by_its_name(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10))})
    (tmp_path / "projects" / "-work" / "s1" / "subagents" / "agent-b.jsonl").mkdir()

    with pytest.raises(NumbersNotAvailable, match=r"^cannot read agent-b\.jsonl: "):
        run_of(tmp_path)


def test_unreadable_file_of_an_unrelated_session_does_not_stop_the_report(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10))})
    write_session(tmp_path, "s2", {"b": dispatched(moment(11), moment(12), plan="/work/other.md")})
    (tmp_path / "projects" / "-work" / "s2" / "subagents" / "agent-c.jsonl").mkdir()

    run = run_of(tmp_path)

    assert len(run.dispatches) == 1


def test_unreadable_file_is_the_reason_when_no_session_names_the_plan(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10), plan="/work/other.md")})
    (tmp_path / "projects" / "-work" / "s1" / "subagents" / "agent-b.jsonl").mkdir()

    with pytest.raises(NumbersNotAvailable, match=r"^cannot read agent-b\.jsonl: "):
        run_of(tmp_path)


def test_subagent_file_that_holds_no_prompt_yet_is_no_dispatch(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10)), "b": []})

    run = run_of(tmp_path)

    assert len(run.dispatches) == 1


_PLAN_READ = {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": PLAN}}


@pytest.mark.parametrize(
    "after_the_reply",
    [[user(moment(11, 1), [{"type": "tool_result", "tool_use_id": "t1"}])], []],
    ids=["only-a-result", "nothing"],
)
def test_fork_without_words_of_the_user_in_another_session_is_no_dispatch(
    tmp_path, after_the_reply
):
    fork = [{"type": "fork-context-ref"}, assistant(moment(11), _PLAN_READ), *after_the_reply]
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10))})
    write_session(tmp_path, "s2", {"fork": fork})

    run = run_of(tmp_path)

    assert len(run.dispatches) == 1


_QUESTION = {"type": "tool_use", "id": "q1", "name": "AskUserQuestion", "input": {}}


@pytest.mark.parametrize(
    "records",
    [
        [assistant(moment(11), _QUESTION), user(moment(13), [{"type": "tool_result"}])],
        [turn_ended(moment(11)), user(moment(13), "go", origin="human")],
        [turn_ended(moment(12)), user(moment(13), "go", origin="human")],
    ],
    ids=["question", "turn-end", "turn-end-at-the-end-of-the-run"],
)
def test_wait_of_the_run_that_ends_in_a_record_of_another_shape_is_an_unknown_format(
    tmp_path, records
):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(12))}, records=records)

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path)


@pytest.mark.parametrize(
    "records",
    [
        [turn_ended(moment(12, 1)), user(moment(13), "go", origin="human")],
        [turn_ended(moment(8)), user(moment(8, 59), "go", origin="human")],
    ],
    ids=["wait-after-the-run", "record-before-the-run"],
)
def test_record_of_another_shape_that_ends_no_wait_of_the_run_is_passed_over(tmp_path, records):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(12))}, records=records)

    run = run_of(tmp_path)

    assert run.waiting == ()


def test_reply_of_another_shape_after_the_run_does_not_end_an_open_wait(tmp_path):
    answer = {"type": "tool_result", "tool_use_id": "q1", "content": "yes"}
    odd = lacking(assistant(moment(12, 30)), "message.usage")
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[assistant(moment(11), _QUESTION), odd, user(moment(13), [answer])],
    )

    run = run_of(tmp_path)

    assert run.waiting == (Span(moment(11), moment(13)),)


def test_native_session_with_part_reviews_runs_from_its_start_to_its_last_tick(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {
            "a": reviewed_part("1", moment(10), moment(11)),
            "b": reviewed_part("2", moment(12), moment(13)),
        },
        records=[
            wrote_start(moment(9), output=2),
            assistant(moment(9, 30), output=3),
            assistant(moment(14), output=4),
        ],
    )

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(9, 45), moment(13, 30)])

    assert run.windows == (Span(moment(9), moment(13, 30)),)
    assert [request.tokens.output for request in run.main_requests] == [2, 3]
    assert [dispatch.block.unit for dispatch in run.dispatches] == ["part 1", "part 2"]


def test_each_native_session_runs_from_its_own_start(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(12))])
    write_session(tmp_path, "s2", {}, records=[wrote_start(moment(14)), assistant(moment(17))])

    run = run_of(
        tmp_path, starts=[moment(9), moment(14)], ticks=[moment(11), moment(16)]
    )

    assert run.windows == (Span(moment(9), moment(11)), Span(moment(14), moment(16)))


def test_start_belongs_to_the_session_that_held_its_line_first(tmp_path):
    line = "Mode: native since 2026-12-24T09:00:00Z"
    read = {"type": "tool_result", "tool_use_id": "t1", "content": line}
    write_session(
        tmp_path,
        "s2-writer",
        {},
        records=[wrote_start(moment(9)), assistant(moment(12))],
    )
    write_session(
        tmp_path,
        "s1-reader",
        {},
        records=[user(moment(14), [read]), assistant(moment(17))],
    )

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11), moment(16)])

    assert run.windows == (Span(moment(9), moment(11)),)


def test_start_that_no_session_holds_is_the_reason_why_there_are_no_numbers(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10))})

    reason = "^no session holds the plan line: Mode: native since 2026-12-24T09:00:00Z$"
    with pytest.raises(NumbersNotAvailable, match=reason):
        run_of(tmp_path, starts=[moment(9)])


def test_native_session_without_a_dispatch_is_a_run(tmp_path):
    write_session(
        tmp_path, "s1", {}, records=[wrote_start(moment(9), output=2), assistant(moment(12))]
    )

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11)])

    assert run.windows == (Span(moment(9), moment(11)),)
    assert run.dispatches == ()
    assert [request.tokens.output for request in run.main_requests] == [2]


def test_record_of_another_shape_in_a_native_session_is_an_unknown_format(tmp_path):
    odd = lacking(assistant(moment(10)), "message.usage")
    write_session(
        tmp_path, "s1", {}, records=[wrote_start(moment(9)), odd, assistant(moment(12))]
    )

    with pytest.raises(NumbersNotAvailable, match="^unknown transcript format$"):
        run_of(tmp_path, starts=[moment(9)], ticks=[moment(11)])


def test_start_without_a_dispatch_and_a_tick_gives_the_reason(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(12))])

    reason = "^no dispatch and no tick follows the native start$"
    with pytest.raises(NumbersNotAvailable, match=reason):
        run_of(tmp_path, starts=[moment(9)])


def test_start_without_a_dispatch_and_a_tick_adds_nothing_beside_another_session(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(10))])
    write_session(tmp_path, "s2", {"a": dispatched(moment(11), moment(12))})

    run = run_of(tmp_path, starts=[moment(9)])

    assert run.windows == (Span(moment(11), moment(12)),)
    assert run.main_requests == ()


def test_unreadable_file_of_a_native_session_without_a_window_is_not_passed_over(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(10))])
    write_session(tmp_path, "s2", {"a": dispatched(moment(11), moment(12))})
    (tmp_path / "projects" / "-work" / "s1" / "subagents" / "agent-b.jsonl").mkdir(parents=True)

    with pytest.raises(NumbersNotAvailable, match=r"^cannot read agent-b\.jsonl: "):
        run_of(tmp_path, starts=[moment(9)])


def test_tick_after_the_last_record_of_a_session_does_not_stretch_its_run(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(12))])

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11), moment(15)])

    assert run.windows == (Span(moment(9), moment(11)),)


def test_tick_after_the_next_start_does_not_stretch_the_earlier_session(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(17))])
    write_session(tmp_path, "s2", {}, records=[wrote_start(moment(12)), assistant(moment(17))])

    run = run_of(
        tmp_path, starts=[moment(9), moment(12)], ticks=[moment(11), moment(14)]
    )

    assert run.windows == (Span(moment(9), moment(11)), Span(moment(12), moment(14)))


def test_tick_at_the_last_record_of_a_session_belongs_to_it(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(12))])

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11), moment(12)])

    assert run.windows == (Span(moment(9), moment(12)),)


def test_tick_at_the_next_start_belongs_to_the_earlier_session(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(17))])
    write_session(tmp_path, "s2", {}, records=[wrote_start(moment(12)), assistant(moment(17))])

    run = run_of(
        tmp_path, starts=[moment(9), moment(12)], ticks=[moment(11), moment(12), moment(14)]
    )

    assert run.windows == (Span(moment(9), moment(12)), Span(moment(12), moment(14)))


def test_tick_at_the_first_dispatch_of_another_session_belongs_to_the_earlier_one(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(17))])
    write_session(tmp_path, "s2", {"a": dispatched(moment(13), moment(15))})

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11), moment(13)])

    assert run.windows == (Span(moment(9), moment(13)), Span(moment(13), moment(15)))


def test_second_start_before_the_last_tick_of_a_session_keeps_its_later_ticks(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {},
        records=[wrote_start(moment(9)), wrote_start(moment(12)), assistant(moment(17))],
    )

    run = run_of(
        tmp_path, starts=[moment(9), moment(12)], ticks=[moment(11), moment(14)]
    )

    assert run.windows == (Span(moment(9), moment(14)),)


def test_time_between_a_native_day_and_a_day_of_builders_is_not_counted(tmp_path):
    write_session(
        tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(17))]
    )
    write_session(tmp_path, "s2", {"a": dispatched(moment(13), moment(15))})

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11), moment(14)])

    assert run.windows == (Span(moment(9), moment(11)), Span(moment(13), moment(15)))


def test_copy_of_a_native_session_does_not_cut_its_ticks(tmp_path):
    review = {"a": reviewed_part("1", moment(10), moment(11))}
    records = [wrote_start(moment(9)), assistant(moment(17))]
    write_session(tmp_path, "s1", review, records=records)
    write_session(tmp_path, "s2", review, records=records)

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(13)])

    assert Span(moment(9), moment(13)) in run.windows
    assert len(run.dispatches) == 1


def went_on(at: datetime) -> dict:
    """The words of the user with which a session goes on after its turn ended."""
    return user(at, "go", origin={"kind": "human"})


@pytest.mark.parametrize(
    ("original", "fork"),
    [("s1", "s2"), ("s2", "s1")],
    ids=["original-sorts-first", "fork-sorts-first"],
)
def test_copy_of_a_session_that_stopped_early_adds_no_window_and_no_wait(
    tmp_path, original, fork
):
    begun = [wrote_start(moment(9)), turn_ended(moment(10, 30))]
    longer = [*begun, went_on(moment(10, 31)), assistant(moment(16))]
    shorter = [*begun, went_on(moment(10, 40)), assistant(moment(12))]
    write_session(tmp_path, original, {}, records=longer)
    write_session(tmp_path, fork, {}, records=shorter)

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(9, 45), moment(16)])

    assert run.windows == (Span(moment(9), moment(16)),)
    assert run.waiting == (Span(moment(10, 30), moment(10, 31)),)


def test_start_belongs_to_the_copy_with_the_latest_reply_not_the_latest_record(tmp_path):
    begun = [wrote_start(moment(9)), turn_ended(moment(10, 30))]
    original = [
        *begun,
        went_on(moment(10, 31)),
        assistant(moment(13)),
        turn_ended(moment(13)),
        went_on(moment(15)),
        assistant(moment(16)),
    ]
    summary = {"type": "system", "subtype": "away_summary", "timestamp": moment(17).isoformat()}
    fork = [
        *begun,
        went_on(moment(10, 40)),
        assistant(moment(12)),
        turn_ended(moment(12)),
        summary,
    ]
    write_session(tmp_path, "s1-fork", {}, records=fork)
    write_session(tmp_path, "s2-original", {}, records=original)

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(9, 45), moment(12), moment(16)])

    assert run.windows == (Span(moment(9), moment(16)),)
    assert run.waiting == (
        Span(moment(10, 30), moment(10, 31)),
        Span(moment(13), moment(15)),
    )


def test_message_that_claude_code_made_up_does_not_give_a_copy_the_start(tmp_path):
    begun = [wrote_start(moment(9))]
    error = assistant(moment(17), text("API Error"), model="<synthetic>")
    write_session(tmp_path, "s1", {}, records=[*begun, assistant(moment(16), output=2)])
    write_session(tmp_path, "s2", {}, records=[*begun, assistant(moment(12), output=3), error])

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(16)])

    assert [request.tokens.output for request in run.main_requests] == [1, 2]


def test_copy_that_lost_the_start_adds_no_wait_although_it_holds_a_dispatch(tmp_path):
    review = {"a": reviewed_part("1", moment(10), moment(11))}
    begun = [wrote_start(moment(9)), turn_ended(moment(10, 30))]
    write_session(
        tmp_path,
        "s1",
        review,
        records=[*begun, went_on(moment(10, 31)), assistant(moment(16))],
    )
    write_session(tmp_path, "s2", review, records=[*begun, went_on(moment(15))])

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(13)])

    assert run.windows == (Span(moment(9), moment(13)), Span(moment(10), moment(11)))
    assert run.waiting == (Span(moment(10, 30), moment(10, 31)),)


def test_copy_that_takes_a_later_start_counts_no_wait_from_before_it(tmp_path):
    begun = [wrote_start(moment(9)), turn_ended(moment(11, 30))]
    original = [*begun, went_on(moment(11, 31)), assistant(moment(16))]
    fork = [
        *begun,
        went_on(moment(14)),
        wrote_start(moment(14, 5)),
        turn_ended(moment(14, 20)),
        went_on(moment(14, 40)),
        assistant(moment(15)),
    ]
    write_session(tmp_path, "s1", {}, records=original)
    write_session(tmp_path, "s2", {}, records=fork)

    run = run_of(tmp_path, starts=[moment(9), moment(14, 5)], ticks=[moment(13, 55), moment(15)])

    assert run.windows == (Span(moment(9), moment(13, 55)), Span(moment(14, 5), moment(15)))
    assert run.waiting == (
        Span(moment(11, 30), moment(11, 31)),
        Span(moment(14, 20), moment(14, 40)),
    )


def test_wait_of_a_native_session_counts_only_up_to_the_end_of_its_window(tmp_path):
    write_session(
        tmp_path,
        "s1",
        {},
        records=[wrote_start(moment(9)), turn_ended(moment(10, 50)), went_on(moment(14))],
    )
    write_session(tmp_path, "s2", {}, records=[wrote_start(moment(12)), assistant(moment(14))])

    run = run_of(tmp_path, starts=[moment(9), moment(12)], ticks=[moment(11), moment(13, 30)])

    assert run.waiting == (Span(moment(10, 50), moment(11)),)


def test_wait_of_a_subagent_session_stays_while_another_session_works(tmp_path):
    returned = user(moment(11), "go", origin={"kind": "human"})
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(12))},
        records=[turn_ended(moment(10)), returned],
    )
    write_session(tmp_path, "s2", {"b": dispatched(moment(9), moment(12))})

    run = run_of(tmp_path)

    assert run.waiting == (Span(moment(10), moment(11)),)


def test_wait_of_a_subagent_session_outside_its_window_is_kept(tmp_path):
    returned = went_on(moment(11))
    write_session(
        tmp_path,
        "s1",
        {"a": dispatched(moment(9), moment(10))},
        records=[turn_ended(moment(10, 30)), returned],
    )
    write_session(tmp_path, "s2", {"b": dispatched(moment(10, 15), moment(12))})

    run = run_of(tmp_path)

    assert run.waiting == (Span(moment(10, 30), moment(11)),)


def test_run_with_a_native_start_and_no_builder_is_native(tmp_path):
    review = {"a": reviewed_part("1", moment(10), moment(11))}
    write_session(tmp_path, "s1", review, records=[wrote_start(moment(9))])

    run = run_of(tmp_path, starts=[moment(9)])

    assert run.mode is Mode.NATIVE


@pytest.mark.parametrize("findings", ["", "x"], ids=["first-build", "fix-round"])
def test_run_with_a_native_start_and_a_builder_is_both(tmp_path, findings):
    built = {"a": dispatched(moment(8), moment(8, 30), findings=findings)}
    write_session(tmp_path, "s1", built, records=[wrote_start(moment(9)), assistant(moment(12))])

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11)])

    assert run.mode is Mode.BOTH
    assert run.windows == (Span(moment(8), moment(11)),)


def test_native_run_ends_with_a_dispatch_that_outlasts_its_last_tick(tmp_path):
    review = {"a": reviewed_part("1", moment(10), moment(12))}
    write_session(tmp_path, "s1", review, records=[wrote_start(moment(9)), assistant(moment(13))])

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11)])

    assert run.windows == (Span(moment(9), moment(12)),)


def test_subagent_run_keeps_its_mode_and_its_windows_despite_later_ticks(tmp_path):
    built = {"a": dispatched(moment(9), moment(10))}
    write_session(tmp_path, "s1", built, records=[assistant(moment(17))])

    run = run_of(tmp_path, ticks=[moment(11)])

    assert run.mode is Mode.SUBAGENTS
    assert run.windows == (Span(moment(9), moment(10)),)


def test_wait_for_the_user_inside_a_native_window_is_counted(tmp_path):
    question = {"type": "tool_use", "id": "q1", "name": "AskUserQuestion", "input": {}}
    answer = {"type": "tool_result", "tool_use_id": "q1", "content": "yes"}
    write_session(
        tmp_path,
        "s1",
        {},
        records=[
            wrote_start(moment(9)),
            assistant(moment(10), question),
            user(moment(10, 20), [answer]),
            assistant(moment(12)),
        ],
    )

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11)])

    assert run.waiting == (Span(moment(10), moment(10, 20)),)


def test_unreadable_transcript_of_an_unrelated_session_leaves_a_native_run(tmp_path):
    write_session(tmp_path, "s1", {}, records=[wrote_start(moment(9)), assistant(moment(12))])
    (tmp_path / "projects" / "-work" / "s2.jsonl").mkdir()

    run = run_of(tmp_path, starts=[moment(9)], ticks=[moment(11)])

    assert run.windows == (Span(moment(9), moment(11)),)


def test_unreadable_transcript_is_the_reason_when_no_session_holds_the_start(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10))})
    (tmp_path / "projects" / "-work" / "s2.jsonl").mkdir()

    with pytest.raises(NumbersNotAvailable, match=r"^cannot read s2\.jsonl: "):
        run_of(tmp_path, starts=[moment(9)])


def test_run_without_a_native_start_and_without_a_builder_has_no_known_mode(tmp_path):
    reviewed = {"a": dispatched(moment(9), moment(10), role="reviewer", reply="VERDICT: approve")}
    write_session(tmp_path, "s1", reviewed)

    run = run_of(tmp_path)

    assert run.mode is None
