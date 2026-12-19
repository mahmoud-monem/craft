from collections.abc import Sequence
from itertools import chain
from typing import Protocol

from checker.model import Violation
from checker.repo import Repo


class Check(Protocol):
    name: str

    def run(self, repo: Repo) -> list[Violation]: ...


class Runner:
    def __init__(self, checks: Sequence[Check]) -> None:
        self._checks = checks

    def run(self, repo: Repo) -> list[Violation]:
        return list(chain.from_iterable(check.run(repo) for check in self._checks))
