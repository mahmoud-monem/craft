from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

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
    entries: tuple[Entry, ...]

    @classmethod
    def parse(cls, text: str) -> Changelog:
        return cls(tuple(_entries_in(MarkdownDoc.parse(text))))

    @property
    def newest(self) -> Entry | None:
        return self.entries[0] if self.entries else None

    def has(self, version: Version) -> bool:
        return any(entry.version == version for entry in self.entries)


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
