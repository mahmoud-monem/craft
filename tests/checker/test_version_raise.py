import json
import subprocess
from pathlib import Path

import pytest

from checker.version_raise import main, problem_with
from tests.checker.tree import write_tree

MANIFEST = ".claude-plugin/plugin.json"
SKILL = "skills/build/SKILL.md"
NOT_RAISED = (
    f"{SKILL} changed, so the version has to go up: the base has 1.5.0, this branch has "
)


def paths(*written: str) -> list[Path]:
    return [Path(path) for path in written]


def test_raised_version_passes():
    assert problem_with(paths(SKILL), before="1.5.0", now="1.5.1") is None


@pytest.mark.parametrize("now", ["1.5.0", "1.4.9"], ids=["same", "lower"])
def test_change_of_the_plugin_without_a_raise_is_a_problem(now):
    assert problem_with(paths("README.md", SKILL), before="1.5.0", now=now) == NOT_RAISED + now


@pytest.mark.parametrize("now", [None, "1.6"], ids=["removed", "malformed"])
def test_change_of_the_plugin_without_a_valid_version_is_a_problem(now):
    assert problem_with(paths(SKILL), before="1.5.0", now=now) == NOT_RAISED + "no valid version"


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
    assert problem_with(paths(changed), before="1.5.0", now="1.5.0") == (
        f"{changed} changed, so the version has to go up: "
        "the base has 1.5.0, this branch has 1.5.0"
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
    assert problem_with(paths(changed), before="1.5.0", now="1.5.0") is None


def test_branch_without_a_change_needs_no_raise():
    assert problem_with([], before="1.5.0", now="1.5.0") is None


def test_base_without_a_version_needs_no_raise():
    assert problem_with(paths(SKILL), before=None, now="1.5.0") is None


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
    assert capsys.readouterr().out == f"{NOT_RAISED}1.5.0\n"


def test_command_accepts_a_change_of_the_plugin_with_a_raise(repository, capsys):
    commit({SKILL: "new\n", MANIFEST: manifest("1.6.0")})

    assert main(["main"]) == 0
    assert capsys.readouterr().out == ""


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


def test_command_names_a_base_that_shares_no_history(repository, capsys):
    git("switch", "-q", "--orphan", "unrelated")
    commit({"README.md": "other\n"})

    assert main(["main"]) == 2
    assert capsys.readouterr().err == "error: git merge-base main HEAD failed\n"


@pytest.mark.parametrize("argv", [[], ["main", "extra"]], ids=["none", "two"])
def test_command_without_exactly_one_base_shows_its_usage(argv, capsys):
    assert main(argv) == 2
    assert capsys.readouterr().err == "usage: python -m checker.version_raise <base>\n"
