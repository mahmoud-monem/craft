from collections.abc import Mapping, Sequence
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

    def __init__(self, pattern: str, sections: Sequence[str], exempt: Path) -> None:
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

    def _problems_with(self, sections: Sequence[Heading]) -> list[Problem]:
        first_by_title = _first_by_title(sections)
        return [
            *self._missing(first_by_title),
            *self._duplicated(sections, first_by_title),
            *self._out_of_order(first_by_title),
            *self._unexpected(sections),
        ]

    def _missing(self, first_by_title: Mapping[str, Heading]) -> list[Problem]:
        return [
            (None, f"missing section: {title}")
            for title in self._sections
            if title not in first_by_title
        ]

    def _duplicated(
        self, sections: Sequence[Heading], first_by_title: Mapping[str, Heading]
    ) -> list[Problem]:
        return [
            (section.line, f"duplicate section: {section.text}")
            for section in sections
            if first_by_title[section.text] is not section
        ]

    def _out_of_order(self, first_by_title: Mapping[str, Heading]) -> list[Problem]:
        expected = [
            section for section in first_by_title.values() if section.text in self._sections
        ]
        problems: list[Problem] = []
        furthest = -1
        for section in expected:
            position = self._sections.index(section.text)
            if position < furthest:
                problems.append((section.line, f"section out of order: {section.text}"))
            furthest = max(furthest, position)
        return problems

    def _unexpected(self, sections: Sequence[Heading]) -> list[Problem]:
        return [
            (section.line, f"unexpected section: {section.text}")
            for section in sections
            if section.text not in self._sections
        ]


def _first_by_title(sections: Sequence[Heading]) -> dict[str, Heading]:
    first_by_title: dict[str, Heading] = {}
    for section in sections:
        first_by_title.setdefault(section.text, section)
    return first_by_title
