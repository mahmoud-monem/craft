from __future__ import annotations

from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.markdown import MarkdownDoc, count_lines
from checker.model import Violation
from checker.repo import Repo


@dataclass(frozen=True)
class NormalizedBody:
    lines: tuple[str, ...]
    first_line_number: int

    @classmethod
    def of(cls, text: str) -> NormalizedBody:
        doc = MarkdownDoc.parse(text)
        body_start = doc.line_count - count_lines(doc.body) + 1
        stripped = [line.rstrip() for line in doc.body.split("\n")]
        leading = next((index for index, line in enumerate(stripped) if line), len(stripped))
        trimmed = stripped[leading:]
        while trimmed and not trimmed[-1]:
            trimmed.pop()
        return cls(tuple(trimmed), body_start + leading)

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
        counterpart = {
            self._rules_path: self._output_style_path,
            self._output_style_path: self._rules_path,
        }
        absent = [path for path in counterpart if not repo.exists(path)]
        if len(absent) == len(counterpart):
            return []
        if absent:
            message = f"missing; must match {counterpart[absent[0]].as_posix()}"
            return [Violation(absent[0], None, self.name, message)]
        return self._compare(repo)

    def _compare(self, repo: Repo) -> list[Violation]:
        bodies: dict[Path, NormalizedBody] = {}

        def inspect(path: Path) -> list[Violation]:
            bodies[path] = NormalizedBody.of(repo.read(path))
            return []

        unreadable = inspect_each([self._rules_path, self._output_style_path], self.name, inspect)
        return unreadable or self._differences(bodies)

    def _differences(self, bodies: dict[Path, NormalizedBody]) -> list[Violation]:
        rules, style = bodies[self._rules_path], bodies[self._output_style_path]
        index = style.first_difference_with(rules)
        if index is None:
            return []
        message = f"differs from {self._rules_path.as_posix()} at body line {index + 1}"
        return [Violation(self._output_style_path, style.file_line_at(index), self.name, message)]
