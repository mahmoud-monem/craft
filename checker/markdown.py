from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import chain

FRONTMATTER_FENCE = "---"
FENCE_PATTERN = re.compile(r"^ {0,3}(`{3,}(?!.*`)|~{3,})(.*)$")
FRONTMATTER_KEY_PATTERN = re.compile(r"^([A-Za-z_][\w-]*):(.*)$")
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
LINK_PATTERN = re.compile(
    r"\[[^\]]*\]\("
    r"(?:<(?P<angled>[^>]*)>|(?P<plain>(?:[^()\s]|\([^()\s]*\))+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
)
CODE_SPAN_PATTERN = re.compile(r"(?<![`\\])(`+)(?!`).*?(?<!`)\1(?!`)")
LINE_PATTERN = re.compile(r"[^\n]*\n|[^\n]+")
EXTERNAL_TARGET_PATTERN = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*:|#)")


class MarkdownParseError(ValueError):
    pass


@dataclass(frozen=True)
class Heading:
    level: int
    text: str
    line: int


@dataclass(frozen=True)
class Link:
    target: str
    line: int


@dataclass(frozen=True)
class MarkdownDoc:
    frontmatter: dict[str, str]
    body: str
    body_start_line: int
    headings: tuple[Heading, ...]
    relative_links: tuple[Link, ...]
    line_count: int
    lines_outside_code: tuple[tuple[int, str], ...]

    @classmethod
    def parse(cls, text: str) -> MarkdownDoc:
        raw_lines = _split_lines(text)
        lines = [line.rstrip("\n") for line in raw_lines]
        frontmatter, body_start = _split_frontmatter(lines)
        outside_code = tuple(_lines_outside_code(lines, body_start))
        headings = tuple(chain.from_iterable(_headings_in(line, n) for n, line in outside_code))
        relative_links = tuple(
            chain.from_iterable(_relative_links_in(line, n) for n, line in outside_code)
        )
        body = "".join(raw_lines[body_start:])
        return cls(
            frontmatter,
            body,
            body_start + 1,
            headings,
            relative_links,
            count_lines(text),
            outside_code,
        )


def count_lines(text: str) -> int:
    return len(_split_lines(text))


def _split_lines(text: str) -> list[str]:
    return LINE_PATTERN.findall(text.replace("\r\n", "\n"))


def _split_frontmatter(lines: Sequence[str]) -> tuple[dict[str, str], int]:
    if not lines or lines[0].strip() != FRONTMATTER_FENCE:
        return {}, 0
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == FRONTMATTER_FENCE:
            return _parse_key_values(lines[1:index]), index + 1
    raise MarkdownParseError("frontmatter block is not terminated")


def _parse_key_values(lines: Sequence[str]) -> dict[str, str]:
    values: dict[str, str] = {}
    current_key: str | None = None
    for line in lines:
        match = FRONTMATTER_KEY_PATTERN.match(line)
        if match:
            current_key = match[1]
            values[current_key] = _unquote(match[2].strip())
        elif current_key is not None and _continues_value(line):
            values[current_key] += "\n" + line.strip()
    return values


def _continues_value(line: str) -> bool:
    return bool(line.strip()) and (line[0].isspace() or line.startswith("- "))


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _lines_outside_code(lines: Sequence[str], start: int) -> Iterator[tuple[int, str]]:
    open_fence: str | None = None
    for number, line in enumerate(lines[start:], start=start + 1):
        if open_fence is not None:
            open_fence = None if _closes(line, open_fence) else open_fence
        elif (match := FENCE_PATTERN.match(line)) is not None:
            open_fence = match[1]
        else:
            yield number, line


def _closes(line: str, open_fence: str) -> bool:
    match = FENCE_PATTERN.match(line)
    return (
        match is not None
        and match[1][0] == open_fence[0]
        and len(match[1]) >= len(open_fence)
        and not match[2].strip()
    )


def _headings_in(line: str, number: int) -> list[Heading]:
    match = HEADING_PATTERN.match(line)
    return [Heading(len(match[1]), match[2], number)] if match else []


def _relative_links_in(line: str, number: int) -> list[Link]:
    prose = CODE_SPAN_PATTERN.sub(_blank, line)
    targets = (_target_of(match) for match in LINK_PATTERN.finditer(prose))
    relative = (target for target in targets if not EXTERNAL_TARGET_PATTERN.match(target))
    return [Link(target, number) for target in relative]


def _target_of(match: re.Match[str]) -> str:
    angled = match["angled"]
    return angled if angled is not None else match["plain"]


def _blank(match: re.Match[str]) -> str:
    return " " * len(match[0])
