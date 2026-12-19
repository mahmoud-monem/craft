from pathlib import Path

import pytest

from checker.model import Violation
from checker.repo import Repo
from checker.runner import run_checks
from tests.checker.stubs import StubCheck


class ExplodingCheck:
    name = "exploding"

    def run(self, repo: Repo) -> list[Violation]:
        raise RuntimeError("programming error")


def violation(rule: str) -> Violation:
    return Violation(Path("a.md"), 1, rule, "message")


def test_no_checks_give_no_violations(tmp_path):
    assert run_checks([], Repo(tmp_path)) == []


def test_violations_keep_check_order(tmp_path):
    first, second, third = violation("one"), violation("two"), violation("three")
    checks = [StubCheck([first, second]), StubCheck([third])]

    assert run_checks(checks, Repo(tmp_path)) == [first, second, third]


def test_exception_inside_a_check_propagates(tmp_path):
    with pytest.raises(RuntimeError, match="programming error"):
        run_checks([ExplodingCheck()], Repo(tmp_path))
