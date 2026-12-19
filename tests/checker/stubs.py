from dataclasses import dataclass, field
from pathlib import Path

from checker.model import Violation
from checker.repo import Repo


@dataclass
class StubCheck:
    violations: list[Violation] = field(default_factory=list)
    name: str = "stub"
    seen_files: list[Path] = field(default_factory=list)

    def run(self, repo: Repo) -> list[Violation]:
        self.seen_files = repo.files("**/*")
        return self.violations
