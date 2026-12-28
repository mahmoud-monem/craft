from datetime import UTC, datetime
from pathlib import Path

import pytest
from run_report.plan_file import PlanFile
from run_report.records import NumbersNotAvailable


def plan_of(folder: Path, text: str) -> Path:
    path = folder / "plan.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_mode_line_gives_the_start_of_the_native_run(tmp_path):
    path = plan_of(tmp_path, "# Plan\n\nMode: native since 2026-12-28T09:15:00Z\n")

    plan = PlanFile.of(path)

    assert plan.native_starts == (datetime(2026, 12, 28, 9, 15, tzinfo=UTC),)


def test_plan_without_a_mode_line_has_no_native_start(tmp_path):
    path = plan_of(tmp_path, "# Plan\n\n## Tasks\n")

    plan = PlanFile.of(path)

    assert plan.native_starts == ()


def test_each_mode_line_gives_a_start_in_the_order_of_the_file(tmp_path):
    path = plan_of(
        tmp_path,
        "Mode: native since 2026-12-28T14:00:00Z\nMode: native since 2026-12-28T09:00:00Z\n",
    )

    plan = PlanFile.of(path)

    assert plan.native_starts == (
        datetime(2026, 12, 28, 14, tzinfo=UTC),
        datetime(2026, 12, 28, 9, tzinfo=UTC),
    )


def test_start_without_a_time_zone_leaves_the_numbers_unavailable(tmp_path):
    path = plan_of(tmp_path, "Mode: native since 2026-12-28T09:15:00\n")

    with pytest.raises(NumbersNotAvailable, match="Mode: native since 2026-12-28T09:15:00"):
        PlanFile.of(path)


def test_start_in_another_time_zone_than_utc_leaves_the_numbers_unavailable(tmp_path):
    path = plan_of(tmp_path, "Mode: native since 2026-12-28T11:15:00+02:00\n")

    reason = r"not in the form .*: Mode: native since 2026-12-28T11:15:00\+02:00$"
    with pytest.raises(NumbersNotAvailable, match=reason):
        PlanFile.of(path)


def test_mode_line_without_a_time_leaves_the_numbers_unavailable(tmp_path):
    path = plan_of(tmp_path, "Mode: native\n")

    with pytest.raises(NumbersNotAvailable, match="Mode: native"):
        PlanFile.of(path)


def test_only_a_heading_that_ends_in_a_tick_names_a_ticked_task(tmp_path):
    path = plan_of(
        tmp_path,
        "### Task 1 — Read the plan  `[x]`\n"
        "### Task 2 — Count the reviews  `[ ]`\n"
        "### Task 3 — Show the `[x]` of a task  `[ ]`\n",
    )

    plan = PlanFile.of(path)

    assert plan.ticked_tasks == {"1"}


def test_ticked_task_that_was_split_off_keeps_its_letter(tmp_path):
    path = plan_of(tmp_path, "### Task 9b — Split off the parser  `[x]`\n")

    plan = PlanFile.of(path)

    assert plan.ticked_tasks == {"9b"}


def test_mode_line_and_heading_inside_a_code_block_do_not_count(tmp_path):
    path = plan_of(
        tmp_path,
        "- Code:\n"
        "  ````markdown\n"
        "  ```\n"
        "Mode: native since 2026-12-28T09:00:00Z\n"
        "### Task 1 — Example  `[x]`\n"
        "  ````\n"
        "~~~\n"
        "~~~ text behind it does not close the block\n"
        "Mode: native\n"
        "~~~\n"
        "Mode: native since 2026-12-28T11:00:00Z\n"
        "### Task 2 — Real  `[x]`\n",
    )

    plan = PlanFile.of(path)

    assert plan.native_starts == (datetime(2026, 12, 28, 11, tzinfo=UTC),)
    assert plan.ticked_tasks == {"2"}


def test_triple_backticks_used_as_inline_code_open_no_code_block(tmp_path):
    path = plan_of(
        tmp_path,
        "```Mode: native``` starts a native run.\n"
        "Mode: native since 2026-12-28T09:00:00Z\n"
        "### Task 1 — One  `[x]`\n",
    )

    plan = PlanFile.of(path)

    assert plan.native_starts == (datetime(2026, 12, 28, 9, tzinfo=UTC),)
    assert plan.ticked_tasks == {"1"}


def test_backtick_behind_tildes_still_opens_a_code_block(tmp_path):
    path = plan_of(tmp_path, "~~~ `markdown`\n### Task 1 — Example  `[x]`\n~~~\n")

    plan = PlanFile.of(path)

    assert plan.ticked_tasks == frozenset()


def test_plan_file_that_does_not_exist_has_no_start_no_tick_and_says_why(tmp_path):
    plan = PlanFile.of(tmp_path / "gone.md")

    assert plan == PlanFile(
        native_starts=(),
        ticked_tasks=frozenset(),
        read_failure="cannot read gone.md: No such file or directory",
    )


def test_line_that_records_a_change_to_subagents_is_no_native_start(tmp_path):
    path = plan_of(
        tmp_path,
        "Mode: native since 2026-12-28T09:00:00Z\n"
        "Mode: subagents since 2026-12-28T11:00:00Z\n",
    )

    plan = PlanFile.of(path)

    assert plan.native_starts == (datetime(2026, 12, 28, 9, tzinfo=UTC),)
