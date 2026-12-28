import json
from datetime import date
from pathlib import Path

import pytest

from checker.changelog import Changelog
from checker.checks.release import ReleaseCheck
from checker.repo import Repo
from checker.set_version import main
from checker.version_raise import problem_with
from tests.checker.tree import write_tree

MANIFEST = ".claude-plugin/plugin.json"
CHANGELOG = "CHANGELOG.md"
TODAY = date(2027, 1, 2)
OLD_ENTRIES = "## 0.7.0 - 2026-12-28\n\n- Now.\n\n## 0.6.0 - 2026-12-27\n\n- Before.\n"


def manifest(version: object) -> str:
    return json.dumps({"name": "craft", "version": version}, indent=2) + "\n"


def contents(root: Path) -> dict[str, str]:
    files = (path for path in root.rglob("*") if path.is_file())
    return {path.relative_to(root).as_posix(): path.read_text(encoding="utf-8") for path in files}


@pytest.fixture
def plugin(tmp_path):
    write_tree(tmp_path, {MANIFEST: manifest("0.7.0"), CHANGELOG: f"# Changelog\n\n{OLD_ENTRIES}"})
    return tmp_path


def test_command_without_a_version_raises_the_last_number(plugin, capsys):
    assert main([], plugin, TODAY) == 0
    assert contents(plugin) == {
        MANIFEST: manifest("0.7.1"),
        CHANGELOG: f"# Changelog\n\n## 0.7.1 - 2027-01-02\n\n{OLD_ENTRIES}",
    }
    assert capsys.readouterr().out == (
        "The version is now 0.7.1. Write what changed into its entry in CHANGELOG.md.\n"
    )


@pytest.mark.parametrize("version", ["1.0.0", "0.5.0"], ids=["higher", "lower"])
def test_command_with_a_version_sets_it_by_hand(plugin, version):
    assert main([version], plugin, TODAY) == 0
    assert contents(plugin) == {
        MANIFEST: manifest(version),
        CHANGELOG: (
            f"# Changelog\n\n## {version} - 2027-01-02\n\nVersion set by hand.\n\n{OLD_ENTRIES}"
        ),
    }


@pytest.mark.parametrize("argv", [[], ["1.0.0"]], ids=["raise", "by hand"])
def test_release_check_accepts_what_the_command_wrote(plugin, argv):
    assert main(argv, plugin, TODAY) == 0
    assert ReleaseCheck(Path(MANIFEST), Path(CHANGELOG)).run(Repo(plugin)) == []


def test_version_check_accepts_a_jump_that_the_command_wrote(plugin):
    assert main(["1.0.0"], plugin, TODAY) == 0
    newest = Changelog.parse(contents(plugin)[CHANGELOG]).newest

    assert newest is not None
    assert problem_with([Path(MANIFEST)], "0.7.0", "1.0.0", newest.set_by_hand) is None


@pytest.mark.parametrize(
    ("argv", "reason"),
    [
        (["0.8"], "error: version is not major.minor.patch: 0.8\n"),
        (["0.6.0"], "error: CHANGELOG.md already has an entry for 0.6.0\n"),
        (["0.7.0"], "error: CHANGELOG.md already has an entry for 0.7.0\n"),
        (["0.8.0", "0.9.0"], "usage: python -m checker.set_version [<version>]\n"),
    ],
    ids=["malformed", "older entry", "current version", "two versions"],
)
def test_refused_version_changes_no_file(plugin, capsys, argv, reason):
    before = contents(plugin)

    assert main(argv, plugin, TODAY) == 2
    assert capsys.readouterr().err == reason
    assert contents(plugin) == before


def test_raise_to_a_version_with_an_entry_changes_no_file(plugin, capsys):
    write_tree(plugin, {MANIFEST: manifest("0.5.9"), CHANGELOG: "## 0.5.10 - 2026-12-28\n"})
    before = contents(plugin)

    assert main([], plugin, TODAY) == 2
    assert capsys.readouterr().err == "error: CHANGELOG.md already has an entry for 0.5.10\n"
    assert contents(plugin) == before


@pytest.mark.parametrize("missing", [MANIFEST, CHANGELOG])
def test_missing_file_changes_no_file(plugin, capsys, missing):
    (plugin / missing).unlink()
    before = contents(plugin)

    assert main(["1.0.0"], plugin, TODAY) == 2
    assert missing in capsys.readouterr().err
    assert contents(plugin) == before


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        (manifest("0.7"), "error: version is not major.minor.patch: 0.7\n"),
        ('{"name": "craft"}', "error: .claude-plugin/plugin.json has no version\n"),
        ("[]", "error: .claude-plugin/plugin.json is not a JSON object\n"),
    ],
    ids=["malformed version", "no version", "no object"],
)
def test_manifest_without_a_version_to_raise_changes_no_file(plugin, capsys, text, reason):
    write_tree(plugin, {MANIFEST: text})
    before = contents(plugin)

    assert main([], plugin, TODAY) == 2
    assert capsys.readouterr().err == reason
    assert contents(plugin) == before


@pytest.mark.parametrize("text", [manifest("0.7"), '{"name": "craft"}'], ids=["malformed", "none"])
def test_version_set_by_hand_needs_no_valid_one_before_it(plugin, text):
    write_tree(plugin, {MANIFEST: text})

    assert main(["1.0.0"], plugin, TODAY) == 0
    assert contents(plugin)[MANIFEST] == manifest("1.0.0")
