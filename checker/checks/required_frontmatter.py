from collections.abc import Mapping
from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.markdown import MarkdownDoc
from checker.model import Violation
from checker.repo import Repo


class RequiredFrontmatterCheck:
    name = "required-frontmatter"

    def __init__(self, requirements: Mapping[Path, Mapping[str, str | None]]) -> None:
        self._requirements = requirements

    def run(self, repo: Repo) -> list[Violation]:
        def inspect(path: Path) -> list[Violation]:
            frontmatter = MarkdownDoc.parse(repo.read(path)).frontmatter
            problems = self._problems(frontmatter, self._requirements[path])
            return [Violation(path, None, self.name, problem) for problem in problems]

        present = [path for path in self._requirements if repo.exists(path)]
        return inspect_each(present, self.name, inspect)

    def _problems(
        self, frontmatter: Mapping[str, str], expected: Mapping[str, str | None]
    ) -> list[str]:
        problems = (_key_problem(frontmatter, key, value) for key, value in expected.items())
        return [problem for problem in problems if problem]


def _key_problem(frontmatter: Mapping[str, str], key: str, expected: str | None) -> str | None:
    if key not in frontmatter:
        return f"frontmatter lacks {key}"
    if not frontmatter[key]:
        return f"frontmatter {key} is empty"
    if expected is not None and frontmatter[key] != expected:
        return f"frontmatter {key} must be {expected}, got {frontmatter[key]}"
    return None
