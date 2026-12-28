import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest
from run_report.git_checkout import GitCheckout

from tests.run_report.repositories import commit, git, init_repository

pytestmark = pytest.mark.usefixtures("own_git_settings")


@pytest.fixture
def repository(tmp_path) -> Path:
    return init_repository(tmp_path / "shop")


def last_commits(repository: Path, count: int = 1) -> str:
    """The range of the latest commits, written with hashes as a dispatch writes it."""
    start = git(repository, "rev-parse", f"HEAD~{count}")
    return f"{start}..{git(repository, 'rev-parse', 'HEAD')}"


def test_added_lines_of_all_files_in_the_range_add_up(repository):
    commit(repository, {"app.py": "one\ntwo\n", "tests/test_app.py": "one\n"})
    commit(repository, {"app.py": "one\ntwo\nthree\n"})

    added = GitCheckout(repository).added_lines(last_commits(repository, 2))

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

    added = GitCheckout(repository).added_lines(last_commits(repository))

    assert added == 1


def test_file_named_like_an_uncounted_folder_counts(repository):
    commit(repository, {"fixtures": "one\n", "docs/generated": "one\n"})

    added = GitCheckout(repository).added_lines(last_commits(repository))

    assert added == 2


def test_binary_file_adds_no_lines(repository):
    commit(repository, {"app.py": "one\n", "icon.png": "\0\x01\x02\n"})

    added = GitCheckout(repository).added_lines(last_commits(repository))

    assert added == 1


def test_renamed_file_adds_only_its_new_lines(repository):
    git(repository, "config", "diff.renames", "false")
    commit(repository, {"old.py": "one\ntwo\nthree\nfour\n"})
    git(repository, "mv", "old.py", "new.py")
    commit(repository, {"new.py": "one\ntwo\nthree\nfour\nfive\n"})

    added = GitCheckout(repository).added_lines(last_commits(repository))

    assert added == 1


def test_lines_of_the_folder_to_leave_out_are_not_counted(repository):
    commit(repository, {"app.py": "one\n", "docs/dev/feature/plan.md": "one\ntwo\n"})

    added = GitCheckout(repository).added_lines(
        last_commits(repository), without=repository / "docs" / "dev" / "feature"
    )

    assert added == 1


def test_folder_to_leave_out_that_is_outside_the_checkout_is_ignored(repository, tmp_path):
    commit(repository, {"app.py": "one\n"})

    added = GitCheckout(repository).added_lines(last_commits(repository), without=tmp_path)

    assert added == 1


def test_root_of_the_checkout_is_not_left_out(repository):
    commit(repository, {"app.py": "one\n"})

    added = GitCheckout(repository).added_lines(last_commits(repository), without=repository)

    assert added == 1


def test_folder_to_leave_out_without_a_change_in_the_range_takes_nothing_away(repository):
    commit(repository, {"app.py": "one\n", "docs/dev/feature-2/plan.md": "one\n"})

    added = GitCheckout(repository).added_lines(
        last_commits(repository), without=repository / "docs" / "dev" / "feature"
    )

    assert added == 2


def test_range_that_does_not_exist_gives_no_count(repository):
    added = GitCheckout(repository).added_lines("0000000..1111111")

    assert added is None


@pytest.mark.parametrize(
    "commit_range",
    ["{base}..HEAD", "{base}..task", "task..{tip}", "{base}..", "{tip}"],
    ids=["ends-in-head", "ends-in-a-branch", "starts-in-a-branch", "open-end", "one-commit"],
)
def test_range_with_an_end_that_can_move_gives_no_count(repository, commit_range):
    base = commit(repository, {"app.py": "one\n"})
    tip = commit(repository, {"app.py": "one\ntwo\n"})
    git(repository, "branch", "task")

    added = GitCheckout(repository).added_lines(commit_range.format(base=base, tip=tip))

    assert added is None


def test_range_of_short_hashes_is_counted(repository):
    base = commit(repository, {"app.py": "one\n"})
    tip = commit(repository, {"app.py": "one\ntwo\n"})

    added = GitCheckout(repository).added_lines(f"{base[:7]}..{tip[:7]}")

    assert added == 1


def test_folder_that_does_not_exist_gives_no_count(tmp_path):
    added = GitCheckout(tmp_path / "gone").added_lines("0000000..1111111")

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
    commit(repository, {"app.py": "one\n"})
    commit_range = last_commits(repository)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

    added = GitCheckout(repository).added_lines(commit_range)

    assert added is None


def test_main_checkout_is_named_after_its_folder(repository):
    name = GitCheckout(repository).name

    assert name == "shop"


def test_worktree_is_named_after_the_main_checkout(repository, tmp_path):
    worktree = tmp_path / "shop-feature"
    git(repository, "worktree", "add", str(worktree))

    name = GitCheckout(worktree).name

    assert name == "shop"


def test_submodule_is_named_after_its_folder_not_after_its_own_name(repository, tmp_path):
    library = init_repository(tmp_path / "library")
    git(
        repository,
        *("-c", "protocol.file.allow=always"),
        *("submodule", "add", "--name", "shared-kit", str(library), "vendor/lib"),
    )

    name = GitCheckout(repository / "vendor" / "lib").name

    assert name == "lib"


def test_checkout_with_a_separate_git_directory_is_named_after_its_folder(tmp_path):
    git(tmp_path, "init", "--separate-git-dir", "store.git", "app")

    name = GitCheckout(tmp_path / "app").name

    assert name == "app"


def test_folder_outside_a_repository_is_named_after_itself(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()

    name = GitCheckout(folder).name

    assert name == "notes"


def test_folder_that_does_not_exist_is_named_after_itself(tmp_path):
    name = GitCheckout(tmp_path / "gone").name

    assert name == "gone"


def test_plan_without_a_tick_has_no_tick_time(repository):
    commit(repository, {"plan.md": "### Task 1 — Read the plan  `[ ]`\n"})

    times = GitCheckout(repository).tick_times(repository / "plan.md")

    assert times == ()


def test_each_tick_gives_the_time_its_author_made_it(repository, monkeypatch):
    plan = repository / "plan.md"
    commit(repository, {"plan.md": "### Task 1 — One  `[ ]`\n### Task 2 — Two  `[ ]`\n"})
    # A rebase moves the committer's date and keeps the author's.
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-28T18:00:00+00:00")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-12-28T10:00:00+00:00")
    commit(repository, {"plan.md": "### Task 1 — One  `[x]`\n### Task 2 — Two  `[ ]`\n"})
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-12-28T12:00:00+01:00")
    commit(repository, {"plan.md": "### Task 1 — One  `[x]`\n### Task 2 — Two  `[x]`\n"})

    times = GitCheckout(repository).tick_times(plan)

    assert times == (
        datetime(2026, 12, 28, 10, tzinfo=UTC),
        datetime(2026, 12, 28, 11, tzinfo=UTC),
    )


def test_tick_in_another_plan_is_not_a_tick_time_of_this_one(repository, monkeypatch):
    commit(repository, {"plan.md": "### Task 1 — One  `[ ]`\n"})
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-12-28T10:00:00+00:00")
    commit(repository, {"other.md": "### Task 1 — One  `[x]`\n"})

    times = GitCheckout(repository).tick_times(repository / "plan.md")

    assert times == ()


def test_ticks_squashed_into_one_commit_leave_the_time_of_that_commit(repository, monkeypatch):
    plan = repository / "plan.md"
    commit(repository, {"plan.md": "### Task 1 — One  `[ ]`\n### Task 2 — Two  `[ ]`\n"})
    main = git(repository, "branch", "--show-current")
    git(repository, "switch", "--create", "feature")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-12-28T10:00:00+00:00")
    commit(repository, {"plan.md": "### Task 1 — One  `[x]`\n### Task 2 — Two  `[ ]`\n"})
    commit(repository, {"plan.md": "### Task 1 — One  `[x]`\n### Task 2 — Two  `[x]`\n"})
    git(repository, "switch", main)
    git(repository, "merge", "--squash", "feature")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-12-28T15:00:00+00:00")
    git(repository, "commit", "--message", "squash")

    times = GitCheckout(repository).tick_times(plan)

    assert times == (datetime(2026, 12, 28, 15, tzinfo=UTC),)


def test_tick_in_a_plan_with_windows_line_endings_has_its_time(repository, monkeypatch):
    commit(repository, {"plan.md": "### Task 1 — One  `[ ]`\r\n"})
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-12-28T10:00:00+00:00")
    commit(repository, {"plan.md": "### Task 1 — One  `[x]`\r\n"})

    times = GitCheckout(repository).tick_times(repository / "plan.md")

    assert times == (datetime(2026, 12, 28, 10, tzinfo=UTC),)


def test_plan_outside_a_repository_has_no_tick_time(tmp_path):
    plan = tmp_path / "plan.md"
    plan.write_text("### Task 1 — One  `[x]`\n", encoding="utf-8")

    times = GitCheckout(tmp_path).tick_times(plan)

    assert times == ()


def test_signature_that_git_is_set_to_show_is_not_read_as_a_tick_time(
    repository, tmp_path, monkeypatch
):
    key = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    git(repository, "config", "gpg.format", "ssh")
    git(repository, "config", "user.signingkey", f"{key}.pub")
    git(repository, "config", "commit.gpgsign", "true")
    git(repository, "config", "log.showSignature", "true")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-12-28T10:00:00+00:00")
    commit(repository, {"plan.md": "### Task 1 — One  `[x]`\n"})

    times = GitCheckout(repository).tick_times(repository / "plan.md")

    assert times == (datetime(2026, 12, 28, 10, tzinfo=UTC),)
