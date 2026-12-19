import json
from pathlib import Path

import pytest

from checker.checks.manifest_paths import ManifestPathsCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree

MANIFEST = ".claude-plugin/plugin.json"
KEYS = ("agents", "outputStyles")


def run_check(root: Path, manifest: object, files: dict[str, str] | None = None) -> list[Violation]:
    write_tree(root, {MANIFEST: json.dumps(manifest), **(files or {})})
    return ManifestPathsCheck(Path(MANIFEST), KEYS).run(Repo(root))


def messages(violations: list[Violation]) -> list[str]:
    return [violation.message for violation in violations]


def test_existing_paths_pass_with_or_without_a_leading_dot_slash(tmp_path):
    manifest = {"agents": ["./agents/a.md", "agents/b.md"], "outputStyles": "./styles/"}
    files = {"agents/a.md": "", "agents/b.md": "", "styles/craft.md": ""}

    assert run_check(tmp_path, manifest, files) == []


def test_missing_path_in_a_list_is_reported_as_written_on_the_manifest(tmp_path):
    manifest = {"agents": ["./agents/a.md", "./agents/gone.md"]}

    assert run_check(tmp_path, manifest, {"agents/a.md": ""}) == [
        Violation(Path(MANIFEST), None, "manifest-paths", "agents path not found: ./agents/gone.md")
    ]


def test_missing_folder_given_as_a_string_is_reported(tmp_path):
    assert messages(run_check(tmp_path, {"outputStyles": "./styles/"})) == [
        "outputStyles path not found: ./styles/"
    ]


def test_keys_that_are_not_listed_or_not_present_are_not_checked(tmp_path):
    assert run_check(tmp_path, {"commands": "./gone/"}) == []


@pytest.mark.parametrize(
    "written",
    ["../outside.md", "./agents/../../outside.md", "/etc/hosts"],
    ids=["parent", "parent-after-a-folder", "absolute"],
)
def test_path_leaving_the_repository_is_reported(tmp_path, written):
    assert messages(run_check(tmp_path, {"agents": [written]})) == [
        f"agents path leaves the repository: {written}"
    ]


def test_missing_manifest_is_skipped(tmp_path):
    assert ManifestPathsCheck(Path(MANIFEST), KEYS).run(Repo(tmp_path)) == []


def test_manifest_that_is_not_valid_json_gives_one_violation_at_the_decoder_position(tmp_path):
    write_tree(tmp_path, {MANIFEST: '{\n  "agents": ["./a.md",]\n}\n'})

    assert ManifestPathsCheck(Path(MANIFEST), KEYS).run(Repo(tmp_path)) == [
        Violation(
            Path(MANIFEST),
            2,
            "manifest-paths",
            "manifest is not valid JSON: Illegal trailing comma before end of array",
        )
    ]


@pytest.mark.parametrize("written", ["", ".", "./"], ids=["empty", "dot", "dot-slash"])
def test_path_naming_the_repository_root_is_reported(tmp_path, written):
    assert messages(run_check(tmp_path, {"outputStyles": written})) == [
        f"outputStyles path names the repository root: {written}"
    ]


def test_manifest_that_is_not_utf8_becomes_a_violation(tmp_path):
    (tmp_path / MANIFEST).parent.mkdir(parents=True)
    (tmp_path / MANIFEST).write_bytes(b"\xff\xfe")

    assert messages(ManifestPathsCheck(Path(MANIFEST), KEYS).run(Repo(tmp_path))) == [
        "file is not valid UTF-8"
    ]


@pytest.mark.parametrize(
    "value", [5, {"a": "b.md"}, ["./a.md", 3]], ids=["number", "object", "list-with-a-number"]
)
def test_value_that_is_not_a_path_or_a_list_of_paths_is_reported(tmp_path, value):
    assert messages(run_check(tmp_path, {"agents": value}, {"a.md": ""})) == [
        "agents must be a path or a list of paths"
    ]


def test_manifest_that_is_not_a_json_object_is_reported(tmp_path):
    assert messages(run_check(tmp_path, ["agents"])) == ["manifest is not a JSON object"]
