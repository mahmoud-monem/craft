from __future__ import annotations

import re
from dataclasses import dataclass

FRONTMATTER_FENCE = "---"
CODE_FENCES = ("```", "~~~")
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
LINK_PATTERN = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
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
    headings: tuple[Heading, ...]
    links: tuple[Link, ...]
    line_count: int

    @classmethod
    def parse(cls, text: str) -> MarkdownDoc:
        lines = text.splitlines()
        frontmatter, body_start = _split_frontmatter(lines)
        headings, links = _scan_outside_code(lines, body_start)
        body = "".join(text.splitlines(keepends=True)[body_start:])
        return cls(frontmatter, body, headings, links, len(lines))


def _split_frontmatter(lines: list[str]) -> tuple[dict[str, str], int]:
    if not lines or lines[0].strip() != FRONTMATTER_FENCE:
        return {}, 0
    for index in range(1, len(lines)):
        if lines[index].strip() == FRONTMATTER_FENCE:
            return _parse_key_values(lines[1:index]), index + 1
    raise MarkdownParseError("frontmatter block is not terminated")


def _parse_key_values(lines: list[str]) -> dict[str, str]:
    pairs = (line.partition(":") for line in lines if ":" in line)
    return {key.strip(): _unquote(value.strip()) for key, _, value in pairs}


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _scan_outside_code(
    lines: list[str], start: int
) -> tuple[tuple[Heading, ...], tuple[Link, ...]]:
    headings: list[Heading] = []
    links: list[Link] = []
    inside_code = False
    for index in range(start, len(lines)):
        line, number = lines[index], index + 1
        if line.lstrip().startswith(CODE_FENCES):
            inside_code = not inside_code
        elif not inside_code:
            headings.extend(_headings_in(line, number))
            links.extend(_links_in(line, number))
    return tuple(headings), tuple(links)


def _headings_in(line: str, number: int) -> list[Heading]:
    match = HEADING_PATTERN.match(line)
    return [Heading(len(match[1]), match[2], number)] if match else []


def _links_in(line: str, number: int) -> list[Link]:
    targets = LINK_PATTERN.findall(line)
    return [Link(t, number) for t in targets if not EXTERNAL_TARGET_PATTERN.match(t)]
