"""Make real git repositories for the tests."""

import subprocess
from pathlib import Path

from tests.checker.tree import write_tree

# Keeps the settings of the person who runs the tests out of the repositories.
GIT_SETTINGS = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "tester",
    "GIT_AUTHOR_EMAIL": "tester@example.com",
    "GIT_COMMITTER_NAME": "tester",
    "GIT_COMMITTER_EMAIL": "tester@example.com",
}


def git(folder: Path, *arguments: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(folder), *arguments], check=True, capture_output=True, encoding="utf-8"
    )
    return done.stdout.strip()


def commit(folder: Path, files: dict[str, str]) -> str:
    """Commit the files and give the commit's hash."""
    write_tree(folder, files)
    git(folder, "add", "--all")
    git(folder, "commit", "--message", "change")
    return git(folder, "rev-parse", "HEAD")


def init_repository(folder: Path) -> Path:
    folder.mkdir()
    git(folder, "init")
    commit(folder, {"README.md": f"{folder.name}\n"})
    return folder
