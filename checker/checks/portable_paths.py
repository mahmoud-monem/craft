import re
from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.checks.scope import plugin_files
from checker.model import Violation
from checker.repo import Repo

USER_NAME = r"[^/\\\s\"'`<>()\[\]{}$%]+"
HOME_PATH_PATTERN = re.compile(
    rf"(?<![\w.~])(?:/Users/|/home/){USER_NAME}"
    rf"|(?i:[a-z]:\\+users\\+){USER_NAME}"
)


class PortablePathCheck:
    name = "portable-paths"

    def run(self, repo: Repo) -> list[Violation]:
        def inspect(path: Path) -> list[Violation]:
            return self._violations_in(path, repo.read(path))

        return inspect_each(plugin_files(repo, "**/*.md", "**/*.json"), self.name, inspect)

    def _violations_in(self, path: Path, text: str) -> list[Violation]:
        violations: list[Violation] = []
        for number, line in enumerate(text.split("\n"), start=1):
            violations.extend(
                Violation(path, number, self.name, f"machine-specific path: {match[0]}")
                for match in HOME_PATH_PATTERN.finditer(line)
            )
        return violations
