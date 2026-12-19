from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

from checker.checks.per_file import collect_each
from checker.markdown import MarkdownDoc
from checker.model import Violation
from checker.repo import Repo


@dataclass(frozen=True)
class NormalizedBody:
    lines: tuple[str, ...]
    first_line_number: int

    @classmethod
    def of(cls, text: str) -> NormalizedBody:
        doc = MarkdownDoc.parse(text)
        stripped = [line.rstrip() for line in doc.body.split("\n")]
        leading = next((index for index, line in enumerate(stripped) if line), len(stripped))
        trimmed = stripped[leading:]
        while trimmed and not trimmed[-1]:
            trimmed.pop()
        return cls(tuple(trimmed), doc.body_start_line + leading)

    def first_difference_with(self, other: NormalizedBody) -> int | None:
        pairs = zip_longest(self.lines, other.lines)
        return next((index for index, (mine, theirs) in enumerate(pairs) if mine != theirs), None)

    def file_line_at(self, index: int) -> int:
        return self.first_line_number + index


class AlwaysOnParityCheck:
    name = "always-on-parity"

    def __init__(self, rules_path: Path, output_style_path: Path) -> None:
        self._rules_path = rules_path
        self._output_style_path = output_style_path

    def run(self, repo: Repo) -> list[Violation]:
        rules_exists = repo.exists(self._rules_path)
        style_exists = repo.exists(self._output_style_path)
        if not rules_exists and not style_exists:
            return []
        if not rules_exists:
            return [self._missing(self._rules_path, self._output_style_path)]
        if not style_exists:
            return [self._missing(self._output_style_path, self._rules_path)]
        return self._compare(repo)

    def _missing(self, absent: Path, present: Path) -> Violation:
        return Violation(absent, None, self.name, f"missing; must match {present.as_posix()}")

    def _compare(self, repo: Repo) -> list[Violation]:
        def read_body(path: Path) -> NormalizedBody:
            return NormalizedBody.of(repo.read(path))

        paths = [self._rules_path, self._output_style_path]
        bodies, unreadable = collect_each(paths, self.name, read_body)
        return unreadable or self._differences(bodies)

    def _differences(self, bodies: Mapping[Path, NormalizedBody]) -> list[Violation]:
        rules, style = bodies[self._rules_path], bodies[self._output_style_path]
        index = style.first_difference_with(rules)
        if index is None:
            return []
        message = f"differs from {self._rules_path.as_posix()} at body line {index + 1}"
        return [Violation(self._output_style_path, style.file_line_at(index), self.name, message)]
