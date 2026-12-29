from pathlib import Path

from checker.checks.required_frontmatter import RequiredFrontmatterCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree

AGENT = "claude/agents/scout.md"
STYLE = "claude/output-styles/craft.md"
REQUIREMENTS = {
    Path(AGENT): {"name": None, "model": None, "omitClaudeMd": "true"},
    Path(STYLE): {"name": None, "force-for-plugin": "true"},
}


def run_check(root: Path, files: dict[str, str]) -> list[Violation]:
    write_tree(root, files)
    return RequiredFrontmatterCheck(REQUIREMENTS).run(Repo(root))


def messages(violations: list[Violation]) -> list[str]:
    return [violation.message for violation in violations]


def test_frontmatter_with_every_key_and_expected_value_passes(tmp_path):
    files = {AGENT: "---\nname: scout\nmodel: haiku\nomitClaudeMd: true\n---\nbody\n"}

    assert run_check(tmp_path, files) == []


def test_missing_key_is_reported_on_the_file(tmp_path):
    files = {AGENT: "---\nname: scout\nomitClaudeMd: true\n---\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(AGENT), None, "required-frontmatter", "frontmatter lacks model")
    ]


def test_key_with_an_empty_value_is_reported(tmp_path):
    files = {AGENT: "---\nname: scout\nmodel:\nomitClaudeMd: true\n---\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(AGENT), None, "required-frontmatter", "frontmatter model is empty")
    ]


def test_value_other_than_the_expected_one_is_reported_with_both_values(tmp_path):
    files = {AGENT: "---\nname: scout\nmodel: haiku\nomitClaudeMd: false\n---\n"}

    assert messages(run_check(tmp_path, files)) == [
        "frontmatter omitClaudeMd must be true, got false"
    ]


def test_file_without_frontmatter_lacks_every_key(tmp_path):
    assert messages(run_check(tmp_path, {STYLE: "# craft\n"})) == [
        "frontmatter lacks name",
        "frontmatter lacks force-for-plugin",
    ]


def test_each_file_is_held_to_its_own_requirements(tmp_path):
    files = {
        AGENT: "---\nname: scout\nmodel: haiku\nomitClaudeMd: true\n---\n",
        STYLE: "---\nname: craft\n---\n",
    }

    assert run_check(tmp_path, files) == [
        Violation(Path(STYLE), None, "required-frontmatter", "frontmatter lacks force-for-plugin")
    ]


def test_listed_file_that_does_not_exist_is_skipped(tmp_path):
    assert run_check(tmp_path, {"README.md": "text\n"}) == []


def test_unterminated_frontmatter_is_a_violation(tmp_path):
    assert messages(run_check(tmp_path, {STYLE: "---\nname: craft\n"})) == [
        "frontmatter block is not terminated"
    ]


def test_forbidden_key_present_is_reported(tmp_path):
    write_tree(tmp_path, {AGENT: "---\nname: scout\nmodel: haiku\neffort: high\n---\n"})
    check = RequiredFrontmatterCheck({Path(AGENT): {"name": None}}, {Path(AGENT): ("model", "effort")})

    assert check.run(Repo(tmp_path)) == [
        Violation(Path(AGENT), None, "required-frontmatter", "frontmatter must not set model"),
        Violation(Path(AGENT), None, "required-frontmatter", "frontmatter must not set effort"),
    ]


def test_absent_forbidden_keys_pass(tmp_path):
    write_tree(tmp_path, {AGENT: "---\nname: scout\n---\n"})
    check = RequiredFrontmatterCheck({Path(AGENT): {"name": None}}, {Path(AGENT): ("model", "effort")})

    assert check.run(Repo(tmp_path)) == []


def test_path_only_in_forbidden_is_still_checked(tmp_path):
    write_tree(tmp_path, {AGENT: "---\nmodel: sonnet\n---\n"})
    check = RequiredFrontmatterCheck({}, {Path(AGENT): ("model",)})

    assert check.run(Repo(tmp_path)) == [
        Violation(Path(AGENT), None, "required-frontmatter", "frontmatter must not set model")
    ]


def test_missing_required_and_present_forbidden_key_are_both_reported(tmp_path):
    write_tree(tmp_path, {AGENT: "---\nmodel: sonnet\n---\n"})
    check = RequiredFrontmatterCheck({Path(AGENT): {"name": None}}, {Path(AGENT): ("model",)})

    assert messages(check.run(Repo(tmp_path))) == [
        "frontmatter lacks name",
        "frontmatter must not set model",
    ]


def test_forbidden_only_path_that_does_not_exist_is_skipped(tmp_path):
    write_tree(tmp_path, {"README.md": "text\n"})
    check = RequiredFrontmatterCheck({}, {Path(AGENT): ("model",)})

    assert check.run(Repo(tmp_path)) == []
