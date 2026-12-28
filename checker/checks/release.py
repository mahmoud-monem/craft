from pathlib import Path

from checker.changelog import Changelog
from checker.checks.per_file import inspect_each
from checker.manifest import VERSION_KEY, parse_manifest
from checker.model import Violation
from checker.repo import Repo
from checker.version import Version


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
        manifest = parse_manifest(text)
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
        newest = Changelog.parse(text).newest
        if newest is None:
            return [Violation(path, None, self.name, "changelog has no entry")]
        if newest.version == version:
            return []
        message = f"newest entry is {newest.version}, the manifest says {version}"
        return [Violation(path, newest.line, self.name, message)]
