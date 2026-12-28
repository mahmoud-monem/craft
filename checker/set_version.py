"""Raise the version of the plugin by one step, or set it by hand.

Usage: python -m checker.set_version [<version>]
"""

import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from checker.changelog import Changelog
from checker.config import CHANGELOG_PATH, CLAUDE_MANIFEST_PATH
from checker.manifest import parse_manifest, with_version, written_version
from checker.version import Version

EXIT_DONE = 0
EXIT_FAILED = 2


class VersionError(ValueError):
    pass


def main(argv: Sequence[str], root: Path, today: date) -> int:
    if len(argv) > 1:
        print("usage: python -m checker.set_version [<version>]", file=sys.stderr)
        return EXIT_FAILED
    try:
        version = _set_version(argv[0] if argv else None, root, today)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_FAILED
    print(
        f"The version is now {version}. "
        f"Write what changed into its entry in {CHANGELOG_PATH.as_posix()}."
    )
    return EXIT_DONE


def _set_version(by_hand: str | None, root: Path, today: date) -> Version:
    manifest_text = (root / CLAUDE_MANIFEST_PATH).read_text(encoding="utf-8")
    changelog = Changelog.parse((root / CHANGELOG_PATH).read_text(encoding="utf-8"))
    current = _current_version(manifest_text)
    version = _parse(current).next_patch() if by_hand is None else _parse(by_hand)
    if changelog.has(version):
        raise VersionError(f"{CHANGELOG_PATH.as_posix()} already has an entry for {version}")
    new_manifest = with_version(manifest_text, version)
    new_changelog = changelog.with_entry(version, today, set_by_hand=by_hand is not None)
    (root / CLAUDE_MANIFEST_PATH).write_text(new_manifest, encoding="utf-8")
    (root / CHANGELOG_PATH).write_text(new_changelog, encoding="utf-8")
    return version


def _current_version(manifest_text: str) -> str:
    manifest = parse_manifest(manifest_text)
    if manifest is None:
        raise VersionError(f"{CLAUDE_MANIFEST_PATH.as_posix()} is not a JSON object")
    written = written_version(manifest)
    if written is None:
        raise VersionError(f"{CLAUDE_MANIFEST_PATH.as_posix()} has no version")
    return written


def _parse(written: str) -> Version:
    version = Version.parse(written)
    if version is None:
        raise VersionError(f"version is not major.minor.patch: {written}")
    return version


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], Path("."), date.today()))
