"""Raise the version of the plugin by one step, or set it by hand.

Usage: python -m checker.set_version [<version>]

The step starts from the version on origin/main. A second run on the same branch
gives its changelog entry another version.
"""

import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from checker.changelog import Changelog
from checker.config import CHANGELOG_PATH, CLAUDE_MANIFEST_PATH
from checker.git_checkout import GitCheckout, GitError
from checker.manifest import parse_manifest, with_version, written_version
from checker.markdown import MarkdownParseError
from checker.version import Version

BASE = "origin/main"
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
    except (OSError, ValueError, GitError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_FAILED
    print(
        f"The version is now {version}. "
        f"Write what changed into its entry in {CHANGELOG_PATH.as_posix()}."
    )
    return EXIT_DONE


def _set_version(by_hand: str | None, root: Path, today: date) -> Version:
    manifest_text = (root / CLAUDE_MANIFEST_PATH).read_text(encoding="utf-8")
    if parse_manifest(manifest_text) is None:
        raise VersionError(f"{CLAUDE_MANIFEST_PATH.as_posix()} is not a JSON object")
    changelog_text = (root / CHANGELOG_PATH).read_text(encoding="utf-8")
    changelog = _parse_changelog(changelog_text, CHANGELOG_PATH.as_posix())
    checkout = GitCheckout(root)
    start = checkout.merge_base(BASE)
    released_text = checkout.file_at(start, CHANGELOG_PATH) or ""
    released = _parse_changelog(released_text, f"{CHANGELOG_PATH.as_posix()} on {BASE}")
    version = _next_version(checkout, start) if by_hand is None else _parse(by_hand)
    renames = _is_newest_unreleased(changelog, released)
    others = changelog.entries[1:] if renames else changelog.entries
    if any(entry.version == version for entry in others):
        raise VersionError(f"{CHANGELOG_PATH.as_posix()} already has an entry for {version}")
    write_entry = changelog.with_newest_renumbered if renames else changelog.with_entry
    new_changelog = write_entry(version, today, set_by_hand=by_hand is not None)
    new_manifest = with_version(manifest_text, version)
    (root / CLAUDE_MANIFEST_PATH).write_text(new_manifest, encoding="utf-8")
    (root / CHANGELOG_PATH).write_text(new_changelog, encoding="utf-8")
    return version


def _is_newest_unreleased(changelog: Changelog, released: Changelog) -> bool:
    if changelog.newest is None:
        return False
    # After a merge, an older entry with the same version is the released one.
    older = {entry.version for entry in changelog.entries[1:]}
    return changelog.newest.version in older or not released.has(changelog.newest.version)


def _parse_changelog(text: str, name: str) -> Changelog:
    try:
        return Changelog.parse(text)
    except MarkdownParseError as error:
        raise VersionError(f"{name}: {error}") from error


def _next_version(checkout: GitCheckout, start: str) -> Version:
    manifest = parse_manifest(checkout.file_at(start, CLAUDE_MANIFEST_PATH) or "")
    written = None if manifest is None else written_version(manifest)
    if written is None:
        raise VersionError(f"{BASE} has no version to raise")
    return _parse(written).next_patch()


def _parse(written: str) -> Version:
    version = Version.parse(written)
    if version is None:
        raise VersionError(f"version is not major.minor.patch: {written}")
    return version


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], Path("."), date.today()))
