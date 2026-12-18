from pathlib import Path

import pytest

from checker.checks.links import LinkCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree


def run_check(root: Path, files: dict[str, str]) -> list[Violation]:
    write_tree(root, files)
    return LinkCheck().run(Repo(root))


def messages(violations: list[Violation]) -> list[str]:
    return [violation.message for violation in violations]


def test_link_to_existing_sibling_passes(tmp_path):
    files = {"skills/build/SKILL.md": "[a](a.md)\n", "skills/build/a.md": ""}

    assert run_check(tmp_path, files) == []


def test_link_to_missing_target_is_reported_with_file_and_line(tmp_path):
    files = {"skills/build/SKILL.md": "text\n[a](gone.md)\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path("skills/build/SKILL.md"), 2, "links", "link target not found: gone.md")
    ]


def test_anchor_is_stripped_before_resolving(tmp_path):
    files = {"skills/build/SKILL.md": "[a](a.md#top)\n", "skills/build/a.md": ""}

    assert run_check(tmp_path, files) == []


def test_link_to_existing_folder_passes(tmp_path):
    files = {"skills/build/SKILL.md": "[d](phases/)\n", "skills/build/phases/a.md": ""}

    assert run_check(tmp_path, files) == []


def test_link_resolves_relative_to_the_linking_files_folder(tmp_path):
    files = {
        "skills/build/phases/one.md": "[up](../SKILL.md) [side](two.md)\n",
        "skills/build/phases/two.md": "",
        "skills/build/SKILL.md": "",
    }

    assert run_check(tmp_path, files) == []


def test_link_leaving_the_skill_folder_is_reported(tmp_path):
    files = {"skills/build/SKILL.md": "[o](../debug/SKILL.md)\n", "skills/debug/SKILL.md": ""}

    assert messages(run_check(tmp_path, files)) == [
        "link leaves skills/build: ../debug/SKILL.md"
    ]


def test_file_outside_skills_may_link_anywhere_in_the_repository(tmp_path):
    files = {"rules/AGENTS.md": "[s](../skills/build/SKILL.md)\n", "skills/build/SKILL.md": ""}

    assert run_check(tmp_path, files) == []


def test_link_leaving_the_repository_is_reported(tmp_path):
    files = {"README.md": "[x](../outside.md)\n"}

    assert messages(run_check(tmp_path, files)) == ["link leaves the repository: ../outside.md"]


def test_absolute_path_link_is_reported(tmp_path):
    files = {"README.md": "[x](/etc/hosts)\n"}

    assert messages(run_check(tmp_path, files)) == ["absolute link: /etc/hosts"]


@pytest.mark.parametrize("folder", ["docs", "tests"])
def test_files_under_docs_and_tests_are_not_checked(tmp_path, folder):
    assert run_check(tmp_path, {f"{folder}/a.md": "[x](gone.md)\n"}) == []


def test_unterminated_frontmatter_is_a_violation(tmp_path):
    assert messages(run_check(tmp_path, {"a.md": "---\nname: x\n"})) == [
        "frontmatter block is not terminated"
    ]


@pytest.mark.parametrize("target", ["./", ".", "sub/.."])
def test_link_to_repository_root_passes_for_a_file_outside_skills(tmp_path, target):
    assert run_check(tmp_path, {"README.md": f"[r]({target})\n"}) == []


@pytest.mark.parametrize("target", ["../../", "../..", "../../sub/.."])
def test_link_to_repository_root_leaves_the_skill_folder(tmp_path, target):
    files = {"skills/build/SKILL.md": f"[r]({target})\n"}

    assert messages(run_check(tmp_path, files)) == [f"link leaves skills/build: {target}"]


def test_percent_encoded_target_finds_the_decoded_file(tmp_path):
    files = {"README.md": "[x](a%20b.md)\n", "a b.md": ""}

    assert run_check(tmp_path, files) == []
