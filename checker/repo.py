from pathlib import Path

IGNORED_DIRECTORIES = frozenset({".git", ".venv", "node_modules"})


class Repo:
    def __init__(self, root: Path) -> None:
        self.root = root

    def files(self, pattern: str) -> list[Path]:
        matches = (path.relative_to(self.root) for path in self.root.glob(pattern))
        return sorted(
            path
            for path in matches
            if (self.root / path).is_file() and not IGNORED_DIRECTORIES & set(path.parts)
        )

    def read(self, path: Path) -> str:
        return (self.root / path).read_text(encoding="utf-8")

    def exists(self, path: Path) -> bool:
        return (self.root / path).exists()

    def is_file(self, path: Path) -> bool:
        return (self.root / path).is_file()
