import subprocess
from pathlib import Path


class GitError(RuntimeError):
    pass


class GitCheckout:
    def __init__(self, root: Path) -> None:
        self._root = root

    def merge_base(self, base: str) -> str:
        return self._git("merge-base", base, "HEAD").strip()

    def changed_since(self, commit: str) -> list[Path]:
        names = self._git("diff", "--name-only", "--no-renames", "-z", commit, "HEAD").split("\0")
        return [Path(name) for name in names if name]

    def file_at(self, commit: str, path: Path) -> str | None:
        name = path.as_posix()
        if not self._git("ls-tree", "--full-tree", commit, "--", name):
            return None
        return self._git("show", f"{commit}:{name}")

    def _git(self, *arguments: str) -> str:
        command = ["git", *arguments]
        try:
            done = subprocess.run(
                command, cwd=self._root, capture_output=True, check=True, encoding="utf-8"
            )
        except subprocess.CalledProcessError as error:
            raise GitError(error.stderr.strip() or f"{' '.join(command)} failed") from error
        return done.stdout
