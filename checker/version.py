from __future__ import annotations

import re
from dataclasses import dataclass

NUMBER = r"(0|[1-9][0-9]*)"
VERSION_PATTERN = re.compile(rf"{NUMBER}\.{NUMBER}\.{NUMBER}")


@dataclass(frozen=True, order=True)
class Version:
    major: int
    minor: int
    patch: int

    @classmethod
    def parse(cls, text: str) -> Version | None:
        match = VERSION_PATTERN.fullmatch(text)
        return cls(*map(int, match.groups())) if match else None

    def next_patch(self) -> Version:
        return Version(self.major, self.minor, self.patch + 1)

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"
