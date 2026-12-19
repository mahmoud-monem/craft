from collections.abc import Sequence
from pathlib import Path

from checker.model import Violation
from checker.repo import Repo


class RequiredFilesCheck:
    name = "required-files"

    def __init__(self, paths: Sequence[Path]) -> None:
        self._paths = paths

    def run(self, repo: Repo) -> list[Violation]:
        return [
            Violation(path, None, self.name, "required file is missing")
            for path in self._paths
            if not repo.is_file(path)
        ]
