"""Check that a branch which changes the plugin raises its version by one step.

Any other version needs a changelog entry that calls it set by hand.

Usage: python -m checker.version_raise <base>
"""

import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from checker.changelog import SET_BY_HAND_LINE, Changelog
from checker.config import CHANGELOG_PATH, CLAUDE_MANIFEST_PATH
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
    except subprocess.CalledProcessError as error:
        reason = error.stderr.strip() or f"{' '.join(error.cmd)} failed"
        print(f"error: {reason}", file=sys.stderr)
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
    start = _git("merge-base", base, "HEAD").strip()
    names = _git("diff", "--name-only", "--no-renames", "-z", start, "HEAD").split("\0")
    changed = [Path(name) for name in names if name]
    now = _version_at("HEAD")
    return problem_with(changed, _version_at(start), now, _is_set_by_hand(now))


def _version_at(commit: str) -> str | None:
    text = _file_at(commit, CLAUDE_MANIFEST_PATH)
    manifest = None if text is None else parse_manifest(text)
    return None if manifest is None else written_version(manifest)


def _is_set_by_hand(version: str | None) -> bool:
    text = _file_at("HEAD", CHANGELOG_PATH)
    newest = None if text is None else Changelog.parse(text).newest
    return newest is not None and newest.set_by_hand and str(newest.version) == version


def _file_at(commit: str, path: Path) -> str | None:
    name = path.as_posix()
    if not _git("ls-tree", "--full-tree", commit, "--", name):
        return None
    return _git("show", f"{commit}:{name}")


def _git(*arguments: str) -> str:
    done = subprocess.run(["git", *arguments], capture_output=True, check=True, encoding="utf-8")
    return done.stdout


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
