from typing import Protocol

from checker.model import Violation
from checker.repo import Repo


class Check(Protocol):
    name: str

    def run(self, repo: Repo) -> list[Violation]: ...


class Runner:
    def __init__(self, checks: list[Check]) -> None:
        self._checks = checks

    def run(self, repo: Repo) -> list[Violation]:
        return [violation for check in self._checks for violation in check.run(repo)]
