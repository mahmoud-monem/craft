from pathlib import Path

from checker.checks.line_budget import Budget, LineBudgetCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree


def lines(count: int) -> str:
    return "line\n" * count


def run_check(root: Path, *budgets: Budget) -> list[Violation]:
    return LineBudgetCheck(list(budgets)).run(Repo(root))


def test_file_under_budget_passes(tmp_path):
    write_tree(tmp_path, {"a.md": lines(9)})

    assert run_check(tmp_path, Budget("a.md", 10)) == []


def test_file_exactly_at_budget_passes(tmp_path):
    write_tree(tmp_path, {"a.md": lines(10)})

    assert run_check(tmp_path, Budget("a.md", 10)) == []


def test_file_one_line_over_budget_reports_both_numbers(tmp_path):
    write_tree(tmp_path, {"a.md": lines(11)})

    assert run_check(tmp_path, Budget("a.md", 10)) == [
        Violation(Path("a.md"), None, "line-budget", "11 lines, budget is 10")
    ]


def test_pattern_matching_several_files_checks_each(tmp_path):
    write_tree(tmp_path, {"p/a.md": lines(3), "p/b.md": lines(1), "p/c.md": lines(3)})

    violations = run_check(tmp_path, Budget("p/*.md", 2))

    assert [violation.path for violation in violations] == [Path("p/a.md"), Path("p/c.md")]


def test_file_without_a_budget_is_ignored(tmp_path):
    write_tree(tmp_path, {"other.md": lines(500)})

    assert run_check(tmp_path, Budget("a.md", 10)) == []


def test_first_matching_budget_wins(tmp_path):
    write_tree(tmp_path, {"refs/core.md": lines(81), "refs/deep/other.md": lines(81)})

    violations = run_check(tmp_path, Budget("refs/core.md", 80), Budget("refs/**/*.md", 300))

    assert violations == [
        Violation(Path("refs/core.md"), None, "line-budget", "81 lines, budget is 80")
    ]


def test_unparseable_file_is_a_violation(tmp_path):
    write_tree(tmp_path, {"a.md": "---\nname: x\n"})

    violations = run_check(tmp_path, Budget("a.md", 10))

    assert [violation.path for violation in violations] == [Path("a.md")]
