from pathlib import Path

import pytest

from checker.repo import Repo
from tests.checker.tree import write_tree


def write(root: Path, relative: str, content: str = "") -> None:
    write_tree(root, {relative: content})


def test_files_returns_sorted_matches_relative_to_root(tmp_path):
    write(tmp_path, "skills/b/SKILL.md")
    write(tmp_path, "skills/a/SKILL.md")

    assert Repo(tmp_path).files("skills/*/SKILL.md") == [
        Path("skills/a/SKILL.md"),
        Path("skills/b/SKILL.md"),
    ]


@pytest.mark.parametrize("ignored", [".git", ".venv", "node_modules"])
def test_files_skips_ignored_directories(tmp_path, ignored):
    write(tmp_path, "keep.md")
    write(tmp_path, f"{ignored}/inner/skip.md")

    assert Repo(tmp_path).files("**/*.md") == [Path("keep.md")]


def test_read_returns_file_text(tmp_path):
    write(tmp_path, "a.md", "hello\n")

    assert Repo(tmp_path).read(Path("a.md")) == "hello\n"


def test_exists_is_true_for_present_and_false_for_missing_file(tmp_path):
    write(tmp_path, "a.md")
    repo = Repo(tmp_path)

    assert repo.exists(Path("a.md"))
    assert not repo.exists(Path("b.md"))


def test_is_file_is_true_for_a_file_and_false_for_a_directory_or_missing_path(tmp_path):
    write(tmp_path, "folder/a.md")
    repo = Repo(tmp_path)

    assert repo.is_file(Path("folder/a.md"))
    assert not repo.is_file(Path("folder"))
    assert not repo.is_file(Path("b.md"))


def test_read_decodes_utf8_regardless_of_locale(tmp_path):
    (tmp_path / "a.md").write_bytes("caf\u00e9 \u2192\n".encode("utf-8"))

    assert Repo(tmp_path).read(Path("a.md")) == "caf\u00e9 \u2192\n"
