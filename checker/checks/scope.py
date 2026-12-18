from pathlib import Path

from checker.repo import Repo

SKILLS_FOLDER = "skills"
EXCLUDED_TOP_FOLDERS = frozenset({"docs", "tests"})


def plugin_files(repo: Repo, *patterns: str) -> list[Path]:
    matches = {path for pattern in patterns for path in repo.files(pattern)}
    return sorted(path for path in matches if path.parts[0] not in EXCLUDED_TOP_FOLDERS)
