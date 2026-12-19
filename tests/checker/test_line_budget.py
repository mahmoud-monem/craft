from pathlib import Path

from checker import config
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


def test_file_with_unterminated_frontmatter_is_still_counted(tmp_path):
    write_tree(tmp_path, {"a.md": "---\nname: x\n" + lines(10)})

    assert run_check(tmp_path, Budget("a.md", 10)) == [
        Violation(Path("a.md"), None, "line-budget", "12 lines, budget is 10")
    ]


def test_file_that_is_not_utf8_is_a_violation(tmp_path):
    (tmp_path / "a.md").write_bytes(b"\xff\xfe\n")

    violations = run_check(tmp_path, Budget("a.md", 10))

    assert [violation.message for violation in violations] == ["file is not valid UTF-8"]


def test_configured_budgets_apply_the_core_limit_before_the_general_reference_limit(tmp_path):
    write_tree(tmp_path, {"skills/build/references/core.md": lines(81)})

    violations = LineBudgetCheck(config.BUDGETS).run(Repo(tmp_path))

    assert [violation.message for violation in violations] == ["81 lines, budget is 80"]
