import json
import subprocess
from pathlib import Path

import pytest

from checker.version_raise import main, problem_with
from tests.checker.tree import write_tree

MANIFEST = ".claude-plugin/plugin.json"
SKILL = "skills/build/SKILL.md"
CHANGELOG = "CHANGELOG.md"
EXPECTED = f"{SKILL} changed, so the version has to be 1.5.1: the base has 1.5.0, this branch has "
RAISE_IT = "Run `uv run python -m checker.set_version`."
USE_IT_OR_SAY_SO = (
    "Use 1.5.1. Only when the owner asked for this version, "
    'add the line "Version set by hand." to its changelog entry.'
)


def paths(*written: str) -> list[Path]:
    return [Path(path) for path in written]


@pytest.mark.parametrize(("before", "now"), [("1.5.0", "1.5.1"), ("1.5.9", "1.5.10")])
def test_last_number_plus_one_passes(before, now):
    assert problem_with(paths(SKILL), before, now, set_by_hand=False) is None


@pytest.mark.parametrize("now", ["1.5.2", "1.6.0", "2.0.0", "1.4.9", "0.5.0"])
def test_any_other_version_is_a_problem(now):
    problem = problem_with(paths("README.md", SKILL), "1.5.0", now, set_by_hand=False)

    assert problem == f"{EXPECTED}{now}. {USE_IT_OR_SAY_SO}"


@pytest.mark.parametrize("now", ["1.5.1", "1.5.2", "1.6.0", "2.0.0", "1.4.9", "0.5.0"])
def test_any_other_version_passes_when_it_is_set_by_hand(now):
    assert problem_with(paths(SKILL), "1.5.0", now, set_by_hand=True) is None


@pytest.mark.parametrize("set_by_hand", [False, True], ids=["raised", "by hand"])
def test_unchanged_version_is_a_problem(set_by_hand):
    problem = problem_with(paths(SKILL), "1.5.0", "1.5.0", set_by_hand)

    assert problem == f"{EXPECTED}1.5.0. {RAISE_IT}"


@pytest.mark.parametrize("set_by_hand", [False, True], ids=["raised", "by hand"])
@pytest.mark.parametrize("now", [None, "1.6"], ids=["removed", "malformed"])
def test_change_of_the_plugin_without_a_valid_version_is_a_problem(now, set_by_hand):
    problem = problem_with(paths(SKILL), "1.5.0", now, set_by_hand)

    assert problem == f"{EXPECTED}no valid version. Use 1.5.1."


@pytest.mark.parametrize(
    "changed",
    [
        "claude/agents/scout.md",
        "rules/AGENTS.md",
        ".claude-plugin/marketplace.json",
        ".antigravity-plugin/plugin.json",
    ],
)
def test_each_folder_of_the_plugin_asks_for_a_raise(changed):
    assert problem_with(paths(changed), "1.5.0", "1.5.0", set_by_hand=False) == (
        f"{changed} changed, so the version has to be 1.5.1: "
        f"the base has 1.5.0, this branch has 1.5.0. {RAISE_IT}"
    )


@pytest.mark.parametrize(
    "changed",
    [
        "README.md",
        "docs/ARCHITECTURE.md",
        "tests/checker/test_cli.py",
        "checker/config.py",
        ".github/workflows/check.yml",
        "skills-notes.md",
        "docs/skills/notes.md",
    ],
)
def test_change_outside_the_plugin_needs_no_raise(changed):
    assert problem_with(paths(changed), "1.5.0", "1.5.0", set_by_hand=False) is None


def test_branch_without_a_change_needs_no_raise():
    assert problem_with([], "1.5.0", "1.5.0", set_by_hand=False) is None


def test_base_without_a_version_needs_no_raise():
    assert problem_with(paths(SKILL), None, "1.5.0", set_by_hand=False) is None


@pytest.fixture
def repository(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    git("init", "-q", "-b", "main")
    commit({MANIFEST: manifest("1.5.0"), SKILL: "old\n", "README.md": "old\n"})
    git("switch", "-q", "-c", "feature")
    return tmp_path


def git(*arguments: str) -> None:
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
    subprocess.run(["git", *identity, *arguments], check=True, capture_output=True)


def commit(files: dict[str, str]) -> None:
    write_tree(Path.cwd(), files)
    git("add", "-A")
    git("commit", "-q", "-m", "change")


def manifest(version: str) -> str:
    return json.dumps({"name": "craft", "version": version})


def test_command_refuses_a_change_of_the_plugin_without_a_raise(repository, capsys):
    commit({SKILL: "new\n"})

    assert main(["main"]) == 1
    assert capsys.readouterr().out == f"{EXPECTED}1.5.0. {RAISE_IT}\n"


def test_command_accepts_a_change_of_the_plugin_with_a_raise(repository, capsys):
    commit({SKILL: "new\n", MANIFEST: manifest("1.5.1")})

    assert main(["main"]) == 0
    assert capsys.readouterr().out == ""


def test_command_accepts_a_version_that_its_entry_calls_set_by_hand(repository):
    changelog = "## 0.7.0 - 2026-12-28\n\nVersion set by hand.\n"
    commit({SKILL: "new\n", MANIFEST: manifest("0.7.0"), CHANGELOG: changelog})

    assert main(["main"]) == 0


@pytest.mark.parametrize(
    "changelog",
    [
        "## 1.6.0 - 2026-12-28\n\n- New.\n",
        "## 1.6.0 - 2026-12-28\n\n## 1.5.0 - 2026-12-25\n\nVersion set by hand.\n",
        "## 1.5.0 - 2026-12-25\n\nVersion set by hand.\n",
    ],
    ids=["no line", "line in an older entry", "no entry for the version"],
)
def test_command_refuses_a_jump_that_its_entry_does_not_call_set_by_hand(
    repository, capsys, changelog
):
    commit({SKILL: "new\n", MANIFEST: manifest("1.6.0"), CHANGELOG: changelog})

    assert main(["main"]) == 1
    assert capsys.readouterr().out == (
        f"{MANIFEST} changed, so the version has to be 1.5.1: "
        f"the base has 1.5.0, this branch has 1.6.0. {USE_IT_OR_SAY_SO}\n"
    )


def test_command_refuses_a_jump_without_a_changelog(repository):
    commit({SKILL: "new\n", MANIFEST: manifest("1.6.0")})

    assert main(["main"]) == 1


def test_command_asks_for_a_raise_after_a_version_set_by_hand(repository, capsys):
    git("switch", "-q", "main")
    commit({CHANGELOG: "## 1.5.0 - 2026-12-28\n\nVersion set by hand.\n"})
    git("switch", "-q", "-c", "next")
    commit({SKILL: "new\n"})

    assert main(["main"]) == 1
    assert capsys.readouterr().out == f"{EXPECTED}1.5.0. {RAISE_IT}\n"


def test_command_counts_a_deleted_file_of_the_plugin_as_a_change(repository, capsys):
    git("rm", "-q", SKILL)
    git("commit", "-q", "-m", "delete")

    assert main(["main"]) == 1
    assert capsys.readouterr().out.startswith(SKILL)


def test_command_counts_a_file_moved_out_of_the_plugin_as_a_change(repository):
    git("mv", SKILL, "notes.md")
    git("commit", "-q", "-m", "move")

    assert main(["main"]) == 1


def test_command_reads_a_file_name_that_is_not_ascii(repository):
    commit({"skills/build/é.md": "new\n"})

    assert main(["main"]) == 1


def test_command_ignores_what_the_base_changed_after_the_branch_started(repository):
    commit({"README.md": "new\n"})
    git("switch", "-q", "main")
    commit({SKILL: "changed on main\n", MANIFEST: manifest("1.6.0")})
    git("switch", "-q", "feature")

    assert main(["main"]) == 0


def test_command_accepts_a_base_without_a_version(repository):
    git("switch", "-q", "main")
    commit({MANIFEST: '{"name": "craft"}'})
    git("switch", "-q", "-c", "first-version")
    commit({SKILL: "new\n", MANIFEST: manifest("1.5.0")})

    assert main(["main"]) == 0


def test_command_accepts_a_base_without_a_manifest(repository):
    git("switch", "-q", "main")
    git("rm", "-q", MANIFEST)
    git("commit", "-q", "-m", "no manifest")
    git("switch", "-q", "-c", "first-manifest")
    commit({SKILL: "new\n", MANIFEST: manifest("1.5.0")})

    assert main(["main"]) == 0


def test_command_reports_a_base_that_git_does_not_know(repository, capsys):
    assert main(["gone"]) == 2
    assert "gone" in capsys.readouterr().err


def test_command_reports_a_changelog_that_it_cannot_read(repository, capsys):
    commit({CHANGELOG: "---\n## 1.5.0 - 2026-12-25\n"})

    assert main(["main"]) == 2
    assert capsys.readouterr().err == "error: CHANGELOG.md: frontmatter block is not terminated\n"


def test_command_names_a_base_that_shares_no_history(repository, capsys):
    git("switch", "-q", "--orphan", "unrelated")
    commit({"README.md": "other\n"})

    assert main(["main"]) == 2
    assert capsys.readouterr().err == "error: git merge-base main HEAD failed\n"


@pytest.mark.parametrize("argv", [[], ["main", "extra"]], ids=["none", "two"])
def test_command_without_exactly_one_base_shows_its_usage(argv, capsys):
    assert main(argv) == 2
    assert capsys.readouterr().err == "usage: python -m checker.version_raise <base>\n"
