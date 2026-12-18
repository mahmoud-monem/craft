import re
from dataclasses import dataclass
from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.checks.scope import plugin_files
from checker.markdown import MarkdownDoc
from checker.model import Violation
from checker.repo import Repo

RULE_ID = r"[A-Z]+-[1-9][0-9]*"
DEFINITION_PATTERN = re.compile(rf"^\s*[-*+]\s+\*\*({RULE_ID})\*\*")
MENTION_PATTERN = re.compile(rf"(?<![\w-])({RULE_ID})(?![\w-])")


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
    def of(cls, path: Path, lines: tuple[tuple[int, str], ...]) -> "ScannedFile":
        definitions = tuple(
            Occurrence(match[1], path, number)
            for number, text in lines
            if (match := DEFINITION_PATTERN.match(text))
        )
        mentions = tuple(
            Occurrence(match[1], path, number)
            for number, text in lines
            for match in MENTION_PATTERN.finditer(text)
        )
        return cls(definitions, mentions)


class RuleIdCheck:
    name = "rule-ids"

    def __init__(self, prefixes: dict[Path, str]) -> None:
        self._prefixes = prefixes

    def run(self, repo: Repo) -> list[Violation]:
        scans: dict[Path, ScannedFile] = {}

        def inspect(path: Path) -> list[Violation]:
            lines = MarkdownDoc.parse(repo.read(path)).lines_outside_code
            scans[path] = ScannedFile.of(path, lines)
            return []

        unreadable = inspect_each(plugin_files(repo, "**/*.md"), self.name, inspect)
        defining = {path: scan for path, scan in scans.items() if path in self._prefixes}
        return [
            *unreadable,
            *self._without_rules(defining),
            *self._wrong_prefixes(defining),
            *self._duplicates(defining),
            *self._undefined_citations(scans, defining),
        ]

    def _without_rules(self, defining: dict[Path, ScannedFile]) -> list[Violation]:
        return [
            Violation(path, None, self.name, "reference defines no rule")
            for path in sorted(defining)
            if not defining[path].definitions
        ]

    def _wrong_prefixes(self, defining: dict[Path, ScannedFile]) -> list[Violation]:
        return [
            Violation(
                path, definition.line, self.name,
                f"{definition.rule_id} does not start with {self._prefixes[path]}-",
            )
            for path in sorted(defining)
            for definition in defining[path].definitions
            if definition.prefix != self._prefixes[path]
        ]

    def _duplicates(self, defining: dict[Path, ScannedFile]) -> list[Violation]:
        first_seen: dict[str, Occurrence] = {}
        violations = []
        for path in sorted(defining):
            for definition in defining[path].definitions:
                first = first_seen.setdefault(definition.rule_id, definition)
                if first is not definition:
                    message = f"{definition.rule_id} is already defined at {first.location}"
                    violations.append(Violation(path, definition.line, self.name, message))
        return violations

    def _undefined_citations(
        self, scans: dict[Path, ScannedFile], defining: dict[Path, ScannedFile]
    ) -> list[Violation]:
        defined = {d.rule_id for scan in defining.values() for d in scan.definitions}
        known_prefixes = set(self._prefixes.values())
        return [
            Violation(path, mention.line, self.name, f"{mention.rule_id} is not defined anywhere")
            for path in sorted(scans)
            for mention in scans[path].mentions
            if mention.prefix in known_prefixes and mention.rule_id not in defined
        ]
