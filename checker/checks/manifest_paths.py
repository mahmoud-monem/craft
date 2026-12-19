import json
import posixpath
from collections.abc import Sequence
from itertools import chain
from pathlib import Path
from typing import TypeGuard

from checker.checks.per_file import inspect_each
from checker.model import Violation
from checker.repo import Repo

NOT_AN_OBJECT_MESSAGE = "manifest is not a JSON object"
REPOSITORY_ROOT = Path(".")


class ManifestPathsCheck:
    name = "manifest-paths"

    def __init__(self, manifest: Path, keys: Sequence[str]) -> None:
        self._manifest = manifest
        self._keys = keys

    def run(self, repo: Repo) -> list[Violation]:
        if not repo.exists(self._manifest):
            return []

        def inspect(path: Path) -> list[Violation]:
            return self._violations_in(repo, path, repo.read(path))

        return inspect_each([self._manifest], self.name, inspect)

    def _violations_in(self, repo: Repo, path: Path, text: str) -> list[Violation]:
        try:
            manifest = json.loads(text)
        except json.JSONDecodeError as error:
            message = f"manifest is not valid JSON: {error.msg}"
            return [Violation(path, error.lineno, self.name, message)]
        problems = self._problems(repo, manifest)
        return [Violation(path, None, self.name, problem) for problem in problems]

    def _problems(self, repo: Repo, manifest: object) -> list[str]:
        if not isinstance(manifest, dict):
            return [NOT_AN_OBJECT_MESSAGE]
        return list(
            chain.from_iterable(
                _key_problems(repo, key, manifest[key]) for key in self._keys if key in manifest
            )
        )


def _key_problems(repo: Repo, key: str, value: object) -> list[str]:
    written_paths = [value] if isinstance(value, str) else value
    if not _is_path_list(written_paths):
        return [f"{key} must be a path or a list of paths"]
    problems = (_path_problem(repo, key, written) for written in written_paths)
    return [problem for problem in problems if problem]


def _is_path_list(value: object) -> TypeGuard[list[str]]:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _path_problem(repo: Repo, key: str, written: str) -> str | None:
    resolved = Path(posixpath.normpath(written))
    if written.startswith("/") or resolved.parts[:1] == ("..",):
        return f"{key} path leaves the repository: {written}"
    if resolved == REPOSITORY_ROOT:
        return f"{key} path names the repository root: {written}"
    if not repo.exists(resolved):
        return f"{key} path not found: {written}"
    return None
