import re
from collections.abc import Mapping
from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.checks.scope import SKILLS_FOLDER
from checker.markdown import MarkdownDoc
from checker.model import Violation
from checker.repo import Repo

BLOCK_SCALAR_INDICATOR = re.compile(r"^[>|][+-]?\d*$")


class SkillFrontmatterCheck:
    name = "skill-frontmatter"

    def __init__(self, max_description_words: int) -> None:
        self._max_description_words = max_description_words

    def run(self, repo: Repo) -> list[Violation]:
        def inspect(path: Path) -> list[Violation]:
            frontmatter = MarkdownDoc.parse(repo.read(path)).frontmatter
            return [Violation(path, None, self.name, m) for m in self._problems(path, frontmatter)]

        return inspect_each(repo.files(f"{SKILLS_FOLDER}/*/SKILL.md"), self.name, inspect)

    def _problems(self, path: Path, frontmatter: Mapping[str, str]) -> list[str]:
        if not frontmatter:
            return ["frontmatter is missing"]
        return [
            *self._name_problems(path.parent.name, frontmatter.get("name")),
            *self._description_problems(frontmatter.get("description")),
        ]

    def _name_problems(self, folder: str, name: str | None) -> list[str]:
        if name is None:
            return ["frontmatter has no name"]
        if name != folder:
            return [f"name '{name}' differs from folder '{folder}'"]
        return []

    def _description_problems(self, description: str | None) -> list[str]:
        if description is None:
            return ["frontmatter has no description"]
        if not description or "\n" in description or BLOCK_SCALAR_INDICATOR.match(description):
            return ["description must be a single line"]
        word_count = len(description.split())
        if word_count > self._max_description_words:
            return [f"description has {word_count} words, limit is {self._max_description_words}"]
        return []
