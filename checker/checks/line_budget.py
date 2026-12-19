from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.markdown import count_lines
from checker.model import Violation
from checker.repo import Repo


@dataclass(frozen=True)
class Budget:
    pattern: str
    max_lines: int


class LineBudgetCheck:
    name = "line-budget"

    def __init__(self, budgets: Sequence[Budget]) -> None:
        self._budgets = budgets

    def run(self, repo: Repo) -> list[Violation]:
        max_lines_by_path = self._first_matching_budget_per_file(repo)

        def inspect(path: Path) -> list[Violation]:
            return self._violations_in(repo, path, max_lines_by_path[path])

        return inspect_each(list(max_lines_by_path), self.name, inspect)

    def _first_matching_budget_per_file(self, repo: Repo) -> dict[Path, int]:
        max_lines_by_path: dict[Path, int] = {}
        for budget in self._budgets:
            for path in repo.files(budget.pattern):
                max_lines_by_path.setdefault(path, budget.max_lines)
        return max_lines_by_path

    def _violations_in(self, repo: Repo, path: Path, max_lines: int) -> list[Violation]:
        line_count = count_lines(repo.read(path))
        if line_count <= max_lines:
            return []
        return [Violation(path, None, self.name, f"{line_count} lines, budget is {max_lines}")]
