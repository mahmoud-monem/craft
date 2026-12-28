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
        return _joined(lines[:place], _entry_head(version, day, set_by_hand), lines[place:])

    def with_newest_renumbered(self, version: Version, day: date, set_by_hand: bool) -> str:
        """Return the text with another version for the newest entry, which must exist."""
        newest = self.entries[0]
        lines = self.text.split("\n")
        below = lines[newest.line :]
        if newest.set_by_hand:
            del below[[line.strip() for line in below].index(SET_BY_HAND_LINE)]
        head = _entry_head(version, day, set_by_hand)
        return _joined(lines[: newest.line - 1], head, below)


def _entry_head(version: Version, day: date, set_by_hand: bool) -> list[str]:
    heading = f"## {version} - {day.isoformat()}"
    return [heading, "", SET_BY_HAND_LINE] if set_by_hand else [heading]


def _joined(*parts: list[str]) -> str:
    texts = ["\n".join(part).strip("\n") for part in parts]
    return "\n\n".join(text for text in texts if text) + "\n"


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
