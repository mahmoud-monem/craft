from dataclasses import dataclass
from pathlib import Path

import pytest

from checker.model import Violation
from checker.repo import Repo
from checker.runner import Runner


@dataclass
class StubCheck:
    name: str
    violations: list[Violation]

    def run(self, repo: Repo) -> list[Violation]:
        return self.violations


class ExplodingCheck:
    name = "exploding"

    def run(self, repo: Repo) -> list[Violation]:
        raise RuntimeError("programming error")


def violation(rule: str) -> Violation:
    return Violation(Path("a.md"), 1, rule, "message")


def test_no_checks_give_no_violations(tmp_path):
    assert Runner([]).run(Repo(tmp_path)) == []


def test_violations_keep_check_order(tmp_path):
    first, second, third = violation("one"), violation("two"), violation("three")
    runner = Runner([StubCheck("a", [first, second]), StubCheck("b", [third])])

    assert runner.run(Repo(tmp_path)) == [first, second, third]


def test_exception_inside_a_check_propagates(tmp_path):
    with pytest.raises(RuntimeError):
        Runner([ExplodingCheck()]).run(Repo(tmp_path))
