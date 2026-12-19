from pathlib import Path

from checker.checks.always_on_parity import AlwaysOnParityCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree

RULES = "rules/AGENTS.md"
STYLE = "claude/output-styles/craft.md"
STYLE_FRONTMATTER = "---\nname: craft\nforce-for-plugin: true\n---\n"


def run_check(root: Path, files: dict[str, str]) -> list[Violation]:
    write_tree(root, files)
    return AlwaysOnParityCheck(Path(RULES), Path(STYLE)).run(Repo(root))


def test_equal_bodies_pass(tmp_path):
    files = {RULES: "# Rules\nbody\n", STYLE: "# Rules\nbody\n"}

    assert run_check(tmp_path, files) == []


def test_frontmatter_trailing_whitespace_and_surrounding_blank_lines_are_ignored(tmp_path):
    files = {
        RULES: "---\nname: rules\n---\n\n# Rules  \nbody\t\n\n",
        STYLE: STYLE_FRONTMATTER + "# Rules\nbody",
    }

    assert run_check(tmp_path, files) == []


def test_first_differing_line_is_reported_on_the_output_style(tmp_path):
    files = {RULES: "# Rules\nsame\none\n", STYLE: STYLE_FRONTMATTER + "# Rules\nsame\ntwo\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(STYLE), 7, "always-on-parity", f"differs from {RULES} at body line 3")
    ]


def test_missing_output_style_is_reported_on_it(tmp_path):
    assert run_check(tmp_path, {RULES: "body\n"}) == [
        Violation(Path(STYLE), None, "always-on-parity", f"missing; must match {RULES}")
    ]


def test_missing_rules_file_is_reported_on_it(tmp_path):
    assert run_check(tmp_path, {STYLE: "body\n"}) == [
        Violation(Path(RULES), None, "always-on-parity", f"missing; must match {STYLE}")
    ]


def test_both_files_missing_is_clean(tmp_path):
    assert run_check(tmp_path, {"README.md": "x\n"}) == []


def test_shorter_output_style_is_reported_after_its_last_line(tmp_path):
    files = {RULES: "one\ntwo\n", STYLE: "one\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(STYLE), 2, "always-on-parity", f"differs from {RULES} at body line 2")
    ]


def test_unreadable_file_becomes_a_violation(tmp_path):
    write_tree(tmp_path, {RULES: "body\n"})
    (tmp_path / STYLE).parent.mkdir(parents=True)
    (tmp_path / STYLE).write_bytes(b"\xff\xfe")

    assert AlwaysOnParityCheck(Path(RULES), Path(STYLE)).run(Repo(tmp_path)) == [
        Violation(Path(STYLE), None, "always-on-parity", "file is not valid UTF-8")
    ]
