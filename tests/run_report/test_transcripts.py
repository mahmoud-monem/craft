from pathlib import Path

import pytest
from run_report.dispatch import Role
from run_report.prices import Request, Tokens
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
)


def run_of(config_folder: Path, plan: str = PLAN):
    return TranscriptStore(config_folder).run_of(Path(plan))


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


def test_file_that_cannot_be_read_is_reported_by_its_name(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10))})
    (tmp_path / "projects" / "-work" / "s1" / "subagents" / "agent-b.jsonl").mkdir()

    with pytest.raises(NumbersNotAvailable, match=r"^cannot read agent-b\.jsonl: "):
        run_of(tmp_path)


def test_subagent_file_that_holds_no_prompt_yet_is_no_dispatch(tmp_path):
    write_session(tmp_path, "s1", {"a": dispatched(moment(9), moment(10)), "b": []})

    run = run_of(tmp_path)

    assert len(run.dispatches) == 1
