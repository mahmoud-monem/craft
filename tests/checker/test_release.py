import json
from pathlib import Path

import pytest

from checker.checks.release import ReleaseCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree

MANIFEST = ".claude-plugin/plugin.json"
CHANGELOG = "CHANGELOG.md"


def run_check(root: Path, manifest: str, changelog: str | None) -> list[Violation]:
    files = {MANIFEST: manifest}
    if changelog is not None:
        files[CHANGELOG] = changelog
    write_tree(root, files)
    return ReleaseCheck(Path(MANIFEST), Path(CHANGELOG)).run(Repo(root))


def manifest_with(version: object) -> str:
    return json.dumps({"name": "craft", "version": version})


def test_newest_entry_with_the_version_of_the_manifest_passes(tmp_path):
    changelog = "# Changelog\n\n## 1.5.0 - 2026-12-25\n\n- New.\n\n## 1.4.0 - 2026-12-24\n"

    assert run_check(tmp_path, manifest_with("1.5.0"), changelog) == []


def test_newest_entry_with_another_version_is_reported_at_its_line(tmp_path):
    changelog = "# Changelog\n\n## 1.4.0 - 2026-12-24\n\n## 1.5.0 - 2026-12-25\n"

    assert run_check(tmp_path, manifest_with("1.5.0"), changelog) == [
        Violation(
            Path(CHANGELOG), 3, "release", "newest entry is 1.4.0, the manifest says 1.5.0"
        )
    ]


def test_manifest_without_a_version_is_reported(tmp_path):
    assert run_check(tmp_path, '{"name": "craft"}', "## 1.5.0 - 2026-12-25\n") == [
        Violation(Path(MANIFEST), None, "release", "version is missing")
    ]


@pytest.mark.parametrize("version", ["1.5", "v1.5.0", 15, None], ids=["two", "v", "number", "null"])
def test_malformed_version_is_reported_as_written(tmp_path, version):
    assert run_check(tmp_path, manifest_with(version), "## 1.5.0 - 2026-12-25\n") == [
        Violation(
            Path(MANIFEST), None, "release", f"version is not major.minor.patch: {version}"
        )
    ]


def test_missing_changelog_is_reported(tmp_path):
    assert run_check(tmp_path, manifest_with("1.5.0"), None) == [
        Violation(Path(CHANGELOG), None, "release", "changelog is missing")
    ]


@pytest.mark.parametrize(
    "changelog",
    [
        "",
        "# Changelog\n",
        "## Unreleased\n",
        "## 1.5.0\n",
        "## 1.5.0 - soon\n",
        "### 1.5.0 - 2026-12-25\n",
        "text ## 1.5.0 - 2026-12-25\n",
    ],
    ids=["empty", "title-only", "no-number", "no-date", "word-date", "deeper", "inside-a-line"],
)
def test_changelog_without_an_entry_is_reported(tmp_path, changelog):
    assert run_check(tmp_path, manifest_with("1.5.0"), changelog) == [
        Violation(Path(CHANGELOG), None, "release", "changelog has no entry")
    ]


def test_heading_inside_a_code_block_is_no_entry(tmp_path):
    changelog = "```\n## 9.9.9 - 2026-12-31\n```\n\n## 1.5.0 - 2026-12-25\n"

    assert run_check(tmp_path, manifest_with("1.5.0"), changelog) == []


@pytest.mark.parametrize("manifest", ["{", "[]"], ids=["no-json", "no-object"])
def test_manifest_that_the_path_check_reports_is_left_to_it(tmp_path, manifest):
    assert run_check(tmp_path, manifest, "## 1.5.0 - 2026-12-25\n") == []


def test_repository_without_a_manifest_is_left_to_the_required_files_check(tmp_path):
    assert ReleaseCheck(Path(MANIFEST), Path(CHANGELOG)).run(Repo(tmp_path)) == []


@pytest.mark.parametrize("unreadable", [MANIFEST, CHANGELOG])
def test_file_that_is_not_utf8_is_reported(tmp_path, unreadable):
    write_tree(tmp_path, {MANIFEST: manifest_with("1.5.0"), CHANGELOG: "## 1.5.0 - 2026-12-25\n"})
    (tmp_path / unreadable).write_bytes(b"\xff\xfe")

    assert ReleaseCheck(Path(MANIFEST), Path(CHANGELOG)).run(Repo(tmp_path)) == [
        Violation(Path(unreadable), None, "release", "file is not valid UTF-8")
    ]
