from collections.abc import Collection, Mapping
from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.markdown import MarkdownDoc
from checker.model import Violation
from checker.repo import Repo


class RequiredFrontmatterCheck:
    name = "required-frontmatter"

    def __init__(
        self,
        requirements: Mapping[Path, Mapping[str, str | None]],
        forbidden: Mapping[Path, Collection[str]] | None = None,
    ) -> None:
        self._requirements = requirements
        self._forbidden = forbidden or {}

    def run(self, repo: Repo) -> list[Violation]:
        def inspect(path: Path) -> list[Violation]:
            frontmatter = MarkdownDoc.parse(repo.read(path)).frontmatter
            expected = self._requirements.get(path, {})
            forbidden = self._forbidden.get(path, ())
            problems = self._problems(frontmatter, expected, forbidden)
            return [Violation(path, None, self.name, problem) for problem in problems]

        paths = sorted(set(self._requirements) | set(self._forbidden))
        present = [path for path in paths if repo.exists(path)]
        return inspect_each(present, self.name, inspect)

    def _problems(
        self,
        frontmatter: Mapping[str, str],
        expected: Mapping[str, str | None],
        forbidden: Collection[str],
    ) -> list[str]:
        required = (_key_problem(frontmatter, key, value) for key, value in expected.items())
        disallowed = (f"frontmatter must not set {key}" for key in forbidden if key in frontmatter)
        return [*[problem for problem in required if problem], *disallowed]


def _key_problem(frontmatter: Mapping[str, str], key: str, expected: str | None) -> str | None:
    if key not in frontmatter:
        return f"frontmatter lacks {key}"
    if not frontmatter[key]:
        return f"frontmatter {key} is empty"
    if expected is not None and frontmatter[key] != expected:
        return f"frontmatter {key} must be {expected}, got {frontmatter[key]}"
    return None
