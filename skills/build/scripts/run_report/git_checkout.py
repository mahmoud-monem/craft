from __future__ import annotations

import re
import subprocess
from collections.abc import Iterator
from datetime import datetime
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from .plan_file import TICKED_HEADING

# A range between two commit hashes, which holds the same commits at any later time.
_FIXED_RANGE = re.compile(r"[0-9a-f]{7,64}\.{2,3}[0-9a-f]{7,64}")
_BINARY = "-"  # what --numstat shows in place of a line count
_UNCOUNTED_FILES = (
    "*.lock",
    "pnpm-lock.yaml",
    "*.snap",
    "*.min.js",
    "*.map",
    "*.json",
    "*.csv",
    "*.svg",
)
_UNCOUNTED_FOLDERS = frozenset({"fixtures", "__fixtures__", "generated", "__generated__"})


class GitCheckout:
    def __init__(self, folder: Path) -> None:
        self._folder = folder

    @property
    def name(self) -> str:
        """The folder name of the main checkout, also from one of its worktrees."""
        git_folder = self._path_from_git("--git-common-dir")
        if git_folder is not None and git_folder.name == ".git":
            return git_folder.parent.name
        # A submodule and a separate git directory keep it elsewhere, under another name.
        # Their worktrees are therefore named after their own folders.
        checkout = self._path_from_git("--show-toplevel")
        return (checkout or self._folder).name

    def added_lines(self, commit_range: str, without: Path | None = None) -> int | None:
        """None also for a range with a name such as HEAD, which has moved on since.

        The lines in the folder `without` are not counted."""
        if not _FIXED_RANGE.fullmatch(commit_range):
            return None
        numstat = self._git(
            "diff",
            "--numstat",
            "-z",
            "--find-renames",
            "--end-of-options",
            commit_range,
            "--",
            *self._pathspecs_without(without),
        )
        if numstat is None:
            return None
        changes = _changes(numstat)
        return sum(int(added) for added, path in changes if added != _BINARY and _counts(path))

    def _pathspecs_without(self, folder: Path | None) -> tuple[str, ...]:
        """No pathspec for a folder that is not below the root of this checkout: git refuses
        one outside, and without the root itself nothing would be left to count."""
        root = None if folder is None else self._path_from_git("--show-toplevel")
        if root is None or root not in folder.resolve().parents:
            return ()
        return (f":(exclude,literal){folder.resolve()}",)

    def tick_times(self, plan: Path) -> tuple[datetime, ...]:
        """When the commits that change a ticked heading were written; a rebase keeps that."""
        printed = self._git(
            "log",
            f"-G{TICKED_HEADING}",
            "--format=%aI",
            # A user's setting would print the signature among the times.
            "--no-show-signature",
            "--",
            str(plan),
        )
        return tuple(sorted(map(datetime.fromisoformat, (printed or "").splitlines())))

    def _path_from_git(self, option: str) -> Path | None:
        printed = self._git("rev-parse", "--path-format=absolute", option)
        return None if printed is None else Path(printed.removesuffix("\n"))

    def _git(self, *arguments: str) -> str | None:
        """What git printed; None when it failed, also because the folder is gone."""
        try:
            done = subprocess.run(
                ["git", "-C", str(self._folder), *arguments],
                capture_output=True,
                check=True,
                encoding="utf-8",
                errors="replace",
            )
        except (OSError, subprocess.CalledProcessError):
            return None
        return done.stdout


def _changes(numstat: str) -> Iterator[tuple[str, str]]:
    """Yield the added lines and the path of each file; a renamed one by its new path."""
    fields = iter(numstat.split("\0"))
    for entry in filter(None, fields):
        added, _, path = entry.split("\t", 2)
        if not path:
            # A rename: the old and the new path follow as fields of their own.
            next(fields)
            path = next(fields)
        yield added, path


def _counts(path: str) -> bool:
    """Say whether the lines of this file are part of the size of a task."""
    file = PurePosixPath(path)
    if _UNCOUNTED_FOLDERS.intersection(file.parts[:-1]):
        return False
    return not any(fnmatchcase(file.name, pattern) for pattern in _UNCOUNTED_FILES)
