from pathlib import Path

import pytest
from run_report.dispatch import DispatchBlock, Role


def test_prompt_without_a_plan_line_is_no_dispatch_block():
    prompt = "Search the repository for callers of parse.\n"

    block = DispatchBlock.parse(prompt)

    assert block is None


def test_block_names_its_plan_task_workdir_and_commit_range():
    prompt = (
        "Read the BRIEF file first.\n"
        "ROLE: reviewer\n"
        "BRIEF: /plugin/briefs/reviewer.md\n"
        "WORKDIR: /work/shop\n"
        "SPEC: /work/shop/docs/spec.md\n"
        "PLAN: /work/shop/docs/plan.md\n"
        "TASK: 9\n"
        "SCOPE: task\n"
        "DIFF: 1a2b3c4..5d6e7f8\n"
    )

    block = DispatchBlock.parse(prompt)

    assert block.plan == Path("/work/shop/docs/plan.md")
    assert block.task == "9"
    assert block.workdir == Path("/work/shop")
    assert block.commit_range == "1a2b3c4..5d6e7f8"


@pytest.mark.parametrize(
    ("line", "task"),
    [("9", "9"), ("9b", "9b"), ("Task 9", "9"), ("Task 9b", "9b")],
    ids=["number", "number-and-letter", "word", "word-and-letter"],
)
def test_task_is_the_bare_number_however_the_line_writes_it(line, task):
    prompt = f"PLAN: /work/plan.md\nTASK: {line}\n"

    block = DispatchBlock.parse(prompt)

    assert block.task == task


@pytest.mark.parametrize("tasks", ["3, 4", "3 4", "3 and 4", "Task 3, Task 4"])
def test_two_tasks_on_one_line_give_no_task(tasks):
    prompt = f"PLAN: /work/plan.md\nTASK: {tasks}\n"

    block = DispatchBlock.parse(prompt)

    assert block.task is None


@pytest.mark.parametrize("line", ["9 — Prices", "Task 9: Prices"], ids=["number", "word"])
def test_task_with_a_title_after_the_number_gives_no_task(line):
    prompt = f"PLAN: /work/plan.md\nTASK: {line}\n"

    block = DispatchBlock.parse(prompt)

    assert block.task is None


def test_build_and_review_that_write_the_task_differently_name_one_task():
    build = DispatchBlock.parse("ROLE: builder\nPLAN: /work/plan.md\nTASK: Task 9\n")
    review = DispatchBlock.parse("ROLE: reviewer\nPLAN: /work/plan.md\nTASK: 9\n")

    assert build.task == review.task == "9"


def test_paths_may_hold_spaces():
    prompt = "PLAN: /work/my shop/docs/plan.md\nWORKDIR: /work/my shop\n"

    block = DispatchBlock.parse(prompt)

    assert block.plan == Path("/work/my shop/docs/plan.md")
    assert block.workdir == Path("/work/my shop")


@pytest.mark.parametrize(
    ("lines", "role"),
    [
        ("ROLE: builder\n", Role.FIRST_BUILD),
        ("ROLE: builder\nFINDINGS: a.py:1 — major — x\n", Role.FIX_ROUND),
        ("ROLE: reviewer\nSCOPE: task\n", Role.FIRST_REVIEW),
        ("ROLE: reviewer\nSCOPE: task\nFINDINGS: a.py:1 — major — x\n", Role.RE_REVIEW),
        ("ROLE: reviewer\nSCOPE: branch\n", Role.BRANCH_REVIEW),
        ("ROLE: reviewer\nSCOPE: branch\nFINDINGS: a.py:1 — major — x\n", Role.BRANCH_REVIEW),
        ("ROLE: explorer\n", Role.OTHER),
        ("", Role.OTHER),
    ],
    ids=[
        "first-build",
        "fix-round",
        "first-review",
        "re-review",
        "branch-review",
        "branch-re-review",
        "unknown-role",
        "no-role",
    ],
)
def test_role_follows_role_scope_and_findings_lines(lines, role):
    block = DispatchBlock.parse(f"PLAN: /work/plan.md\n{lines}")

    assert block.role is role


@pytest.mark.parametrize(
    ("role", "is_plan_review"),
    [("plan-reviewer", True), ("reviewer", False), ("builder", False), ("explorer", False)],
)
def test_only_the_plan_reviewer_makes_a_plan_review(role, is_plan_review):
    block = DispatchBlock.parse(f"ROLE: {role}\nPLAN: /work/plan.md\n")

    assert block.is_plan_review is is_plan_review


@pytest.mark.parametrize("findings", ["FINDINGS:\n", "FINDINGS:   \n\n"], ids=["bare", "blank"])
def test_empty_findings_line_counts_as_none(findings):
    block = DispatchBlock.parse(f"ROLE: builder\nPLAN: /work/plan.md\n{findings}")

    assert block.role is Role.FIRST_BUILD


def test_findings_listed_below_the_findings_line_count():
    prompt = "ROLE: builder\nPLAN: /work/plan.md\nFINDINGS:\na.py:1 — major — x\n"

    block = DispatchBlock.parse(prompt)

    assert block.role is Role.FIX_ROUND


def test_field_lines_quoted_in_the_findings_are_not_read():
    prompt = (
        "ROLE: builder\nPLAN: /work/plan.md\nTASK: 2\n"
        "FINDINGS:\nPLAN: /other/plan.md\nTASK: 3\nSCOPE: branch\n"
    )

    block = DispatchBlock.parse(prompt)

    assert block.plan == Path("/work/plan.md")
    assert block.task == "2"
    assert block.role is Role.FIX_ROUND


def test_plan_line_without_a_path_is_no_dispatch_block():
    block = DispatchBlock.parse("ROLE: builder\nPLAN:\n")

    assert block is None


def test_lines_that_are_missing_give_no_task_workdir_or_commit_range():
    block = DispatchBlock.parse("PLAN: /work/plan.md\n")

    assert block.task is None
    assert block.workdir is None
    assert block.commit_range is None


def test_diff_line_without_a_range_gives_no_commit_range():
    block = DispatchBlock.parse("PLAN: /work/plan.md\nDIFF:\n")

    assert block.commit_range is None


def test_review_of_a_part_names_the_part_and_is_about_that_part():
    prompt = "ROLE: reviewer\nPLAN: /work/plan.md\nTASK: 1, 2, 3\nSCOPE: part\nPART: 1\n"

    block = DispatchBlock.parse(prompt)

    assert block.part == "1"
    assert block.unit == "part 1"


@pytest.mark.parametrize("line", ["", "PART:\n"], ids=["no-line", "bare-line"])
def test_block_without_a_part_is_about_its_task(line):
    block = DispatchBlock.parse(f"ROLE: reviewer\nPLAN: /work/plan.md\nTASK: 9\n{line}")

    assert block.part is None
    assert block.unit == "9"


def test_part_line_quoted_in_the_findings_is_not_read():
    prompt = "ROLE: reviewer\nPLAN: /work/plan.md\nTASK: 2\nFINDINGS:\nPART: 1\n"

    block = DispatchBlock.parse(prompt)

    assert block.part is None
    assert block.unit == "2"
