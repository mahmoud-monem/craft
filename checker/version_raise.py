"""Check that a branch which changes the plugin raises its version by one step.

Any other version needs a changelog entry that calls it set by hand.

Usage: python -m checker.version_raise <base>
"""

import sys
from collections.abc import Sequence
from pathlib import Path

from checker.changelog import SET_BY_HAND_LINE, Changelog
from checker.config import CHANGELOG_PATH, CLAUDE_MANIFEST_PATH
from checker.git_checkout import GitCheckout, GitError
from checker.manifest import parse_manifest, written_version
from checker.markdown import MarkdownParseError
from checker.version import Version

PLUGIN_FOLDERS = frozenset({"skills", "claude", "rules", ".claude-plugin", ".antigravity-plugin"})
EXIT_CLEAN = 0
EXIT_NOT_RAISED = 1
EXIT_FAILED = 2


def main(argv: Sequence[str]) -> int:
    if len(argv) != 1:
        print("usage: python -m checker.version_raise <base>", file=sys.stderr)
        return EXIT_FAILED
    try:
        problem = _problem_since(argv[0])
    except GitError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_FAILED
    except MarkdownParseError as error:
        print(f"error: {CHANGELOG_PATH.as_posix()}: {error}", file=sys.stderr)
        return EXIT_FAILED
    if problem is None:
        return EXIT_CLEAN
    print(problem)
    return EXIT_NOT_RAISED


def problem_with(
    changed: Sequence[Path], before: str | None, now: str | None, set_by_hand: bool
) -> str | None:
    of_plugin = [path for path in changed if path.parts[0] in PLUGIN_FOLDERS]
    base = _parse(before)
    if not of_plugin or base is None:
        return None
    current = _parse(now)
    expected = base.next_patch()
    if current == expected or (set_by_hand and current not in (None, base)):
        return None
    return (
        f"{of_plugin[0].as_posix()} changed, so the version has to be {expected}: "
        f"the base has {base}, this branch has {current or 'no valid version'}. "
        f"{_advice(current, base)}"
    )


def _advice(current: Version | None, base: Version) -> str:
    if current == base:
        return "Run `uv run python -m checker.set_version`."
    if current is None:
        return f"Use {base.next_patch()}."
    return (
        f"Use {base.next_patch()}. Only when the owner asked for this version, "
        f'add the line "{SET_BY_HAND_LINE}" to its changelog entry.'
    )


def _parse(written: str | None) -> Version | None:
    return None if written is None else Version.parse(written)


def _problem_since(base: str) -> str | None:
    checkout = GitCheckout(Path("."))
    start = checkout.merge_base(base)
    before = _version_in(checkout.file_at(start, CLAUDE_MANIFEST_PATH))
    now = _version_in(checkout.file_at("HEAD", CLAUDE_MANIFEST_PATH))
    set_by_hand = _is_set_by_hand(now, checkout.file_at("HEAD", CHANGELOG_PATH))
    return problem_with(checkout.changed_since(start), before, now, set_by_hand)


def _version_in(manifest_text: str | None) -> str | None:
    manifest = None if manifest_text is None else parse_manifest(manifest_text)
    return None if manifest is None else written_version(manifest)


def _is_set_by_hand(version: str | None, changelog_text: str | None) -> bool:
    newest = None if changelog_text is None else Changelog.parse(changelog_text).newest
    return newest is not None and newest.set_by_hand and str(newest.version) == version


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
