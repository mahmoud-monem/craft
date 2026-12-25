"""Check that a branch which changes the plugin raises its version.

Usage: python -m checker.version_raise <base>
"""

import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from checker.config import CLAUDE_MANIFEST_PATH
from checker.manifest import VERSION_KEY, parse_manifest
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
    if problem is None:
        return EXIT_CLEAN
    print(problem)
    return EXIT_NOT_RAISED


def problem_with(changed: Sequence[Path], before: str | None, now: str | None) -> str | None:
    of_plugin = [path for path in changed if path.parts[0] in PLUGIN_FOLDERS]
    base = _parse(before)
    current = _parse(now)
    if not of_plugin or base is None or (current is not None and current > base):
        return None
    return (
        f"{of_plugin[0].as_posix()} changed, so the version has to go up: "
        f"the base has {base}, this branch has {current or 'no valid version'}"
    )


def _parse(written: str | None) -> Version | None:
    return None if written is None else Version.parse(written)


def _problem_since(base: str) -> str | None:
    start = _git("merge-base", base, "HEAD").strip()
    names = _git("diff", "--name-only", "--no-renames", "-z", start, "HEAD").split("\0")
    changed = [Path(name) for name in names if name]
    return problem_with(changed, _version_at(start), _version_at("HEAD"))


def _version_at(commit: str) -> str | None:
    path = CLAUDE_MANIFEST_PATH.as_posix()
    if not _git("ls-tree", "--full-tree", commit, "--", path):
        return None
    manifest = parse_manifest(_git("show", f"{commit}:{path}"))
    if manifest is None or VERSION_KEY not in manifest:
        return None
    return str(manifest[VERSION_KEY])


def _git(*arguments: str) -> str:
    done = subprocess.run(["git", *arguments], capture_output=True, check=True, encoding="utf-8")
    return done.stdout


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
