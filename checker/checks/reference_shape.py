from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.checks.scope import plugin_files
from checker.markdown import Heading, MarkdownDoc
from checker.model import Violation
from checker.repo import Repo

REFERENCES_PATTERN = "skills/build/references/**/*.md"
CORE_REFERENCE = Path("skills/build/references/core.md")
SECTION_LEVEL = 2
REQUIRED_SECTIONS = ("Rules", "Examples", "When not to apply", "Sources")

Problem = tuple[int | None, str]


class ReferenceShapeCheck:
    name = "reference-shape"

    def run(self, repo: Repo) -> list[Violation]:
        def inspect(path: Path) -> list[Violation]:
            headings = MarkdownDoc.parse(repo.read(path)).headings
            sections = [heading for heading in headings if heading.level == SECTION_LEVEL]
            return [
                Violation(path, line, self.name, message)
                for line, message in [*_missing(sections), *_out_of_order(sections), *_unexpected(sections)]
            ]

        references = [
            path for path in plugin_files(repo, REFERENCES_PATTERN) if path != CORE_REFERENCE
        ]
        return inspect_each(references, self.name, inspect)


def _missing(sections: list[Heading]) -> list[Problem]:
    titles = {section.text for section in sections}
    return [
        (None, f"missing section: {title}") for title in REQUIRED_SECTIONS if title not in titles
    ]


def _out_of_order(sections: list[Heading]) -> list[Problem]:
    problems: list[Problem] = []
    furthest = -1
    for section in sections:
        if section.text not in REQUIRED_SECTIONS:
            continue
        position = REQUIRED_SECTIONS.index(section.text)
        if position < furthest:
            problems.append((section.line, f"section out of order: {section.text}"))
        furthest = max(furthest, position)
    return problems


def _unexpected(sections: list[Heading]) -> list[Problem]:
    return [
        (section.line, f"unexpected section: {section.text}")
        for section in sections
        if section.text not in REQUIRED_SECTIONS
    ]
