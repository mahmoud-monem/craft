from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

from checker.markdown import Heading, MarkdownDoc
from checker.version import Version

SET_BY_HAND_LINE = "Version set by hand."
ENTRY_LEVEL = 2
ENTRY_PATTERN = re.compile(r"(\S+) - \d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class Entry:
    version: Version
    line: int
    set_by_hand: bool


@dataclass(frozen=True)
class Changelog:
    text: str
    entries: tuple[Entry, ...]

    @classmethod
    def parse(cls, text: str) -> Changelog:
        return cls(text, tuple(_entries_in(MarkdownDoc.parse(text))))

    @property
    def newest(self) -> Entry | None:
        return self.entries[0] if self.entries else None

    def has(self, version: Version) -> bool:
        return any(entry.version == version for entry in self.entries)

    def with_entry(self, version: Version, day: date, set_by_hand: bool) -> str:
        lines = self.text.split("\n")
        place = self.newest.line - 1 if self.newest else len(lines)
        entry = [f"## {version} - {day.isoformat()}"]
        if set_by_hand:
            entry.append(SET_BY_HAND_LINE)
        parts = ["\n".join(lines[:place]), *entry, "\n".join(lines[place:])]
        return "\n\n".join(part.strip("\n") for part in parts if part.strip("\n")) + "\n"


def _entries_in(doc: MarkdownDoc) -> Iterator[Entry]:
    sections = [heading for heading in doc.headings if heading.level <= ENTRY_LEVEL]
    borders = [*(heading.line for heading in sections), doc.line_count + 1]
    for heading, end in zip(sections, borders[1:], strict=True):
        version = _entry_version(heading)
        if version is not None:
            yield Entry(version, heading.line, _says_set_by_hand(doc, heading.line, end))


def _entry_version(heading: Heading) -> Version | None:
    match = ENTRY_PATTERN.fullmatch(heading.text)
    if heading.level != ENTRY_LEVEL or match is None:
        return None
    return Version.parse(match[1])


def _says_set_by_hand(doc: MarkdownDoc, start: int, end: int) -> bool:
    return any(
        start < number < end and line.strip() == SET_BY_HAND_LINE
        for number, line in doc.lines_outside_code
    )
