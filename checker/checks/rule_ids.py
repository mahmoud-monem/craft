from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from itertools import chain
from pathlib import Path

from checker.checks.per_file import collect_each
from checker.checks.scope import plugin_files
from checker.markdown import MarkdownDoc
from checker.model import Violation
from checker.repo import Repo

RULE_ID = r"[A-Z]+-[1-9][0-9]*"
DEFINITION_PATTERN = re.compile(rf"^\s*[-*+]\s+\*\*({RULE_ID})\*\*")
MENTION_PATTERN = re.compile(rf"(?<![A-Za-z0-9-])({RULE_ID})(?![A-Za-z0-9-])")


@dataclass(frozen=True)
class Occurrence:
    rule_id: str
    path: Path
    line: int

    @property
    def prefix(self) -> str:
        return self.rule_id.split("-")[0]

    @property
    def location(self) -> str:
        return f"{self.path.as_posix()}:{self.line}"


@dataclass(frozen=True)
class ScannedFile:
    definitions: tuple[Occurrence, ...]
    mentions: tuple[Occurrence, ...]

    @classmethod
    def of(cls, path: Path, lines: Sequence[tuple[int, str]]) -> ScannedFile:
        definitions = tuple(
            Occurrence(match[1], path, number)
            for number, text in lines
            if (match := DEFINITION_PATTERN.match(text))
        )
        mentions = tuple(
            chain.from_iterable(_mentions_on_line(path, number, text) for number, text in lines)
        )
        return cls(definitions, mentions)


def _mentions_on_line(path: Path, number: int, text: str) -> list[Occurrence]:
    return [Occurrence(match[1], path, number) for match in MENTION_PATTERN.finditer(text)]


def _definitions_of(files: Mapping[Path, ScannedFile]) -> list[Occurrence]:
    return list(chain.from_iterable(files[path].definitions for path in sorted(files)))


def _mentions_of(files: Mapping[Path, ScannedFile]) -> list[Occurrence]:
    return list(chain.from_iterable(files[path].mentions for path in sorted(files)))


class RuleIdCheck:
    name = "rule-ids"

    def __init__(self, prefixes: Mapping[Path, str], references_glob: str) -> None:
        self._prefixes = prefixes
        self._references_glob = references_glob

    def run(self, repo: Repo) -> list[Violation]:
        def scan(path: Path) -> ScannedFile:
            lines = MarkdownDoc.parse(repo.read(path)).lines_outside_code
            return ScannedFile.of(path, lines)

        scans, unreadable = collect_each(plugin_files(repo, "**/*.md"), self.name, scan)
        defining = {path: file for path, file in scans.items() if path in self._prefixes}
        return [
            *unreadable,
            *self._without_prefixes(repo),
            *self._without_rules(defining),
            *self._wrong_prefixes(defining),
            *self._duplicates(defining),
            *self._undefined_citations(scans, defining, self._unreadable_prefixes(unreadable)),
        ]

    def _without_prefixes(self, repo: Repo) -> list[Violation]:
        return [
            Violation(path, None, self.name, "reference has no rule-ID prefix")
            for path in plugin_files(repo, self._references_glob)
            if path not in self._prefixes
        ]

    def _without_rules(self, defining: Mapping[Path, ScannedFile]) -> list[Violation]:
        return [
            Violation(path, None, self.name, "reference defines no rule")
            for path in sorted(defining)
            if not defining[path].definitions
        ]

    def _wrong_prefixes(self, defining: Mapping[Path, ScannedFile]) -> list[Violation]:
        return [
            Violation(
                definition.path, definition.line, self.name,
                f"{definition.rule_id} does not start with {self._prefixes[definition.path]}-",
            )
            for definition in _definitions_of(defining)
            if definition.prefix != self._prefixes[definition.path]
        ]

    def _duplicates(self, defining: Mapping[Path, ScannedFile]) -> list[Violation]:
        first_seen: dict[str, Occurrence] = {}
        violations = []
        for definition in _definitions_of(defining):
            first = first_seen.setdefault(definition.rule_id, definition)
            if first is not definition:
                message = f"{definition.rule_id} is already defined at {first.location}"
                violations.append(Violation(definition.path, definition.line, self.name, message))
        return violations

    def _unreadable_prefixes(self, unreadable: Sequence[Violation]) -> set[str]:
        return {
            self._prefixes[violation.path]
            for violation in unreadable
            if violation.path in self._prefixes
        }

    def _undefined_citations(
        self,
        scans: Mapping[Path, ScannedFile],
        defining: Mapping[Path, ScannedFile],
        unreadable_prefixes: AbstractSet[str],
    ) -> list[Violation]:
        defined = {definition.rule_id for definition in _definitions_of(defining)}
        known_prefixes = set(self._prefixes.values()) - unreadable_prefixes
        return [
            Violation(
                mention.path, mention.line, self.name, f"{mention.rule_id} is not defined anywhere"
            )
            for mention in _mentions_of(scans)
            if mention.prefix in known_prefixes and mention.rule_id not in defined
        ]
