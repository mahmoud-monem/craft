import subprocess
from pathlib import Path

from tests.checker.tree import write_tree


def git(*arguments: str) -> None:
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
    subprocess.run(["git", *identity, *arguments], check=True, capture_output=True)


def commit(files: dict[str, str]) -> None:
    write_tree(Path.cwd(), files)
    git("add", "-A")
    git("commit", "-q", "-m", "change")
