import json
import re
from pathlib import Path

from checker.checks.per_file import inspect_each
from checker.markdown import Heading, MarkdownDoc
from checker.model import Violation
from checker.repo import Repo
from checker.version import Version

VERSION_KEY = "version"
ENTRY_LEVEL = 2
ENTRY_PATTERN = re.compile(r"(\S+) - \d{4}-\d{2}-\d{2}")


class ReleaseCheck:
    name = "release"

    def __init__(self, manifest: Path, changelog: Path) -> None:
        self._manifest = manifest
        self._changelog = changelog

    def run(self, repo: Repo) -> list[Violation]:
        if not repo.exists(self._manifest):
            return []

        def inspect(path: Path) -> list[Violation]:
            return self._violations_in(repo, path, repo.read(path))

        return inspect_each([self._manifest], self.name, inspect)

    def _violations_in(self, repo: Repo, path: Path, text: str) -> list[Violation]:
        manifest = _json_object(text)
        if manifest is None:
            return []
        if VERSION_KEY not in manifest:
            return [Violation(path, None, self.name, "version is missing")]
        written = str(manifest[VERSION_KEY])
        version = Version.parse(written)
        if version is None:
            message = f"version is not major.minor.patch: {written}"
            return [Violation(path, None, self.name, message)]
        return self._changelog_violations(repo, version)

    def _changelog_violations(self, repo: Repo, version: Version) -> list[Violation]:
        if not repo.exists(self._changelog):
            return [Violation(self._changelog, None, self.name, "changelog is missing")]

        def inspect(path: Path) -> list[Violation]:
            return self._entry_violations(path, repo.read(path), version)

        return inspect_each([self._changelog], self.name, inspect)

    def _entry_violations(self, path: Path, text: str, version: Version) -> list[Violation]:
        for heading in MarkdownDoc.parse(text).headings:
            newest = _entry_version(heading)
            if newest is None:
                continue
            if newest == version:
                return []
            message = f"newest entry is {newest}, the manifest says {version}"
            return [Violation(path, heading.line, self.name, message)]
        return [Violation(path, None, self.name, "changelog has no entry")]


def _json_object(text: str) -> dict[str, object] | None:
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def _entry_version(heading: Heading) -> Version | None:
    match = ENTRY_PATTERN.fullmatch(heading.text)
    if heading.level != ENTRY_LEVEL or match is None:
        return None
    return Version.parse(match[1])
