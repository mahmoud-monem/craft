import subprocess
from pathlib import Path

import pytest
from run_report.git_checkout import GitCheckout

from tests.checker.tree import write_tree


@pytest.fixture(autouse=True)
def _own_git_settings(monkeypatch):
    """Keep the settings of the person who runs the tests out of the repositories."""
    settings = {
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "tester",
        "GIT_AUTHOR_EMAIL": "tester@example.com",
        "GIT_COMMITTER_NAME": "tester",
        "GIT_COMMITTER_EMAIL": "tester@example.com",
    }
    for name, value in settings.items():
        monkeypatch.setenv(name, value)


def git(folder: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True)


def commit(folder: Path, files: dict[str, str]) -> None:
    write_tree(folder, files)
    git(folder, "add", "--all")
    git(folder, "commit", "--message", "change")


@pytest.fixture
def repository(tmp_path) -> Path:
    folder = tmp_path / "shop"
    folder.mkdir()
    git(folder, "init")
    commit(folder, {"README.md": "shop\n"})
    return folder


def test_added_lines_of_all_files_in_the_range_add_up(repository):
    commit(repository, {"app.py": "one\ntwo\n", "tests/test_app.py": "one\n"})
    commit(repository, {"app.py": "one\ntwo\nthree\n"})

    added = GitCheckout(repository).added_lines("HEAD~2..HEAD")

    assert added == 4


@pytest.mark.parametrize(
    "path",
    [
        "uv.lock",
        "package-lock.json",
        "web/pnpm-lock.yaml",
        "tests/__snapshots__/view.snap",
        "static/app.min.js",
        "static/app.js.map",
        "config/settings.json",
        "data/prices.csv",
        "assets/logo.svg",
        "tests/fixtures/order.py",
        "src/__fixtures__/order.ts",
        "generated/client.py",
        "src/__generated__/types.ts",
    ],
)
def test_file_that_does_not_count_adds_no_lines(repository, path):
    commit(repository, {"app.py": "one\n", path: "one\ntwo\n"})

    added = GitCheckout(repository).added_lines("HEAD~1..HEAD")

    assert added == 1


def test_file_named_like_an_uncounted_folder_counts(repository):
    commit(repository, {"fixtures": "one\n", "docs/generated": "one\n"})

    added = GitCheckout(repository).added_lines("HEAD~1..HEAD")

    assert added == 2


def test_binary_file_adds_no_lines(repository):
    commit(repository, {"app.py": "one\n", "icon.png": "\0\x01\x02\n"})

    added = GitCheckout(repository).added_lines("HEAD~1..HEAD")

    assert added == 1


def test_renamed_file_adds_only_its_new_lines(repository):
    git(repository, "config", "diff.renames", "false")
    commit(repository, {"old.py": "one\ntwo\nthree\nfour\n"})
    git(repository, "mv", "old.py", "new.py")
    commit(repository, {"new.py": "one\ntwo\nthree\nfour\nfive\n"})

    added = GitCheckout(repository).added_lines("HEAD~1..HEAD")

    assert added == 1


def test_range_that_does_not_exist_gives_no_count(repository):
    added = GitCheckout(repository).added_lines("0000000..1111111")

    assert added is None


def test_folder_that_does_not_exist_gives_no_count(tmp_path):
    added = GitCheckout(tmp_path / "gone").added_lines("HEAD~1..HEAD")

    assert added is None


def test_range_that_reads_as_an_option_writes_nothing(repository, tmp_path):
    written = tmp_path / "written"

    added = GitCheckout(repository).added_lines(f"--output={written}")

    assert added is None
    assert not written.exists()


def test_range_that_is_only_the_name_of_a_file_gives_no_count(repository):
    added = GitCheckout(repository).added_lines("README.md")

    assert added is None


def test_computer_without_git_gives_no_count(repository, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

    added = GitCheckout(repository).added_lines("HEAD~1..HEAD")

    assert added is None


def test_main_checkout_is_named_after_its_folder(repository):
    name = GitCheckout(repository).name

    assert name == "shop"


def test_worktree_is_named_after_the_main_checkout(repository, tmp_path):
    worktree = tmp_path / "shop-feature"
    git(repository, "worktree", "add", str(worktree))

    name = GitCheckout(worktree).name

    assert name == "shop"


def test_folder_outside_a_repository_is_named_after_itself(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()

    name = GitCheckout(folder).name

    assert name == "notes"


def test_folder_that_does_not_exist_is_named_after_itself(tmp_path):
    name = GitCheckout(tmp_path / "gone").name

    assert name == "gone"
