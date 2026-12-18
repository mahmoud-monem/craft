from dataclasses import dataclass
from pathlib import Path

from checker.__main__ import main
from checker.model import Violation
from checker.repo import Repo


@dataclass
class StubCheck:
    violations: list[Violation]
    name: str = "stub"

    def run(self, repo: Repo) -> list[Violation]:
        return self.violations


def builder_of(*violations: Violation):
    return lambda: [StubCheck(list(violations))]


def test_clean_tree_exits_zero_and_prints_nothing(tmp_path, capsys):
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == ""


def test_violation_exits_one_and_prints_path_line_rule_message(tmp_path, capsys):
    found = Violation(Path("skills/a.md"), 7, "rule-x", "too long")

    exit_code = main([str(tmp_path)], builder_of(found))

    assert exit_code == 1
    assert capsys.readouterr().out == "skills/a.md:7: rule-x: too long\n"


def test_violation_without_line_prints_path_rule_message(tmp_path, capsys):
    found = Violation(Path("a.md"), None, "rule-x", "missing")

    main([str(tmp_path)], builder_of(found))

    assert capsys.readouterr().out == "a.md: rule-x: missing\n"


def test_missing_path_argument_exits_two(capsys):
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err.lower()
