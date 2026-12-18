from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.checks.scope import plugin_files
from checker.markdown import Heading, MarkdownDoc
from checker.model import Violation
from checker.repo import Repo

SECTION_LEVEL = 2

Problem = tuple[int | None, str]


class ReferenceShapeCheck:
    name = "reference-shape"

    def __init__(self, pattern: str, sections: tuple[str, ...], exempt: Path) -> None:
        self._pattern = pattern
        self._sections = sections
        self._exempt = exempt

    def run(self, repo: Repo) -> list[Violation]:
        def inspect(path: Path) -> list[Violation]:
            headings = MarkdownDoc.parse(repo.read(path)).headings
            sections = [heading for heading in headings if heading.level == SECTION_LEVEL]
            return [
                Violation(path, line, self.name, message)
                for line, message in self._problems_with(sections)
            ]

        references = [path for path in plugin_files(repo, self._pattern) if path != self._exempt]
        return inspect_each(references, self.name, inspect)

    def _problems_with(self, sections: list[Heading]) -> list[Problem]:
        return [
            *self._missing(sections),
            *self._duplicated(sections),
            *self._out_of_order(sections),
            *self._unexpected(sections),
        ]

    def _missing(self, sections: list[Heading]) -> list[Problem]:
        titles = {section.text for section in sections}
        return [
            (None, f"missing section: {title}") for title in self._sections if title not in titles
        ]

    def _duplicated(self, sections: list[Heading]) -> list[Problem]:
        seen: set[str] = set()
        problems: list[Problem] = []
        for section in sections:
            if section.text in seen:
                problems.append((section.line, f"duplicate section: {section.text}"))
            seen.add(section.text)
        return problems

    def _out_of_order(self, sections: list[Heading]) -> list[Problem]:
        problems: list[Problem] = []
        furthest = -1
        for section in self._first_occurrences(sections):
            position = self._sections.index(section.text)
            if position < furthest:
                problems.append((section.line, f"section out of order: {section.text}"))
            furthest = max(furthest, position)
        return problems

    def _first_occurrences(self, sections: list[Heading]) -> list[Heading]:
        first_by_title = {}
        for section in sections:
            if section.text in self._sections:
                first_by_title.setdefault(section.text, section)
        return list(first_by_title.values())

    def _unexpected(self, sections: list[Heading]) -> list[Problem]:
        return [
            (section.line, f"unexpected section: {section.text}")
            for section in sections
            if section.text not in self._sections
        ]
