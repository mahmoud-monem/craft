from pathlib import Path

import pytest

from checker.checks.rule_ids import RuleIdCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree

REFERENCES = "skills/build/references"
REFERENCES_GLOB = f"{REFERENCES}/**/*.md"
CLEAN_CODE = f"{REFERENCES}/clean-code.md"
TESTING = f"{REFERENCES}/testing.md"
PREFIXES = {
    Path(CLEAN_CODE): "CC",
    Path(TESTING): "TEST",
    Path(f"{REFERENCES}/core.md"): "LLM",
}


def run_check(root: Path, files: dict[str, str]) -> list[Violation]:
    write_tree(root, files)
    return RuleIdCheck(PREFIXES, REFERENCES_GLOB).run(Repo(root))


def messages(violations: list[Violation]) -> list[str]:
    return [violation.message for violation in violations]


def test_unique_ids_with_matching_prefixes_pass(tmp_path):
    files = {CLEAN_CODE: "- **CC-1** Name things.\n- **CC-2** Keep it small.\n"}

    assert run_check(tmp_path, files) == []


def test_id_defined_twice_in_one_file_is_reported_on_the_second_definition(tmp_path):
    files = {CLEAN_CODE: "- **CC-1** One.\n- **CC-1** Again.\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(CLEAN_CODE), 2, "rule-ids", f"CC-1 is already defined at {CLEAN_CODE}:1")
    ]


def test_id_defined_in_two_files_is_reported_on_the_later_file(tmp_path):
    files = {CLEAN_CODE: "- **CC-1** One.\n", TESTING: "- **CC-1** Again.\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(TESTING), 1, "rule-ids", "CC-1 does not start with TEST-"),
        Violation(Path(TESTING), 1, "rule-ids", f"CC-1 is already defined at {CLEAN_CODE}:1"),
    ]


def test_definition_with_the_prefix_of_another_file_is_reported(tmp_path):
    files = {CLEAN_CODE: "- **CC-1** One.\n", TESTING: "- **CC-2** Misplaced.\n- **TEST-1** Ok.\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(TESTING), 1, "rule-ids", "CC-2 does not start with TEST-")
    ]


def test_existing_reference_without_a_rule_is_reported(tmp_path):
    files = {CLEAN_CODE: "No rules here.\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(CLEAN_CODE), None, "rule-ids", "reference defines no rule")
    ]


def test_reference_without_a_prefix_entry_is_reported(tmp_path):
    go = f"{REFERENCES}/stacks/go.md"
    files = {CLEAN_CODE: "- **CC-1** One.\n", go: "- **GO-1** One.\n- **GO-1** Again.\nSee GO-9.\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path(go), None, "rule-ids", "reference has no rule-ID prefix")
    ]


def test_listed_reference_that_does_not_exist_is_skipped(tmp_path):
    assert run_check(tmp_path, {"README.md": "text\n"}) == []


def test_cited_id_defined_nowhere_is_reported_at_the_citation(tmp_path):
    files = {CLEAN_CODE: "- **CC-1** One.\n", "skills/build/SKILL.md": "text\nSee CC-7.\n"}

    assert run_check(tmp_path, files) == [
        Violation(Path("skills/build/SKILL.md"), 2, "rule-ids", "CC-7 is not defined anywhere")
    ]


def test_gaps_in_numbering_are_allowed(tmp_path):
    files = {CLEAN_CODE: "- **CC-1** One.\n- **CC-9** Nine.\n"}

    assert run_check(tmp_path, files) == []


def test_ids_inside_fenced_code_are_neither_definitions_nor_citations(tmp_path):
    fenced = "```\n- **CC-1** Example.\nSee CC-8.\n```\n"
    files = {CLEAN_CODE: "- **CC-2** Real.\n" + fenced, "skills/build/SKILL.md": fenced}

    assert run_check(tmp_path, files) == []


@pytest.mark.parametrize("token", ["RFC-9110", "UTF-8", "SHA-256", "CC-01", "CC-0", "CC-1-2"])
def test_tokens_that_are_not_known_rule_ids_are_not_citations(tmp_path, token):
    files = {CLEAN_CODE: "- **CC-1** One.\n", "skills/build/SKILL.md": f"See {token}.\n"}

    assert run_check(tmp_path, files) == []


def test_core_reference_may_cite_ids_defined_elsewhere(tmp_path):
    files = {
        CLEAN_CODE: "- **CC-1** One.\n",
        f"{REFERENCES}/core.md": "- **LLM-1** Own rule. Distills CC-1.\n",
    }

    assert run_check(tmp_path, files) == []


def test_citation_in_docs_or_tests_is_out_of_scope(tmp_path):
    files = {CLEAN_CODE: "- **CC-1** One.\n", "docs/dev/plan.md": "CC-7\n", "tests/a.md": "CC-8\n"}

    assert run_check(tmp_path, files) == []


def test_definition_style_item_in_an_unlisted_file_does_not_define_the_id(tmp_path):
    files = {CLEAN_CODE: "- **CC-1** One.\n", "skills/build/SKILL.md": "- **CC-5** Not a rule.\n"}

    assert messages(run_check(tmp_path, files)) == ["CC-5 is not defined anywhere"]


def test_unreadable_file_becomes_a_violation(tmp_path):
    write_tree(tmp_path, {CLEAN_CODE: "- **CC-1** One.\n"})
    (tmp_path / "skills/build/SKILL.md").write_bytes(b"\xff\xfe")

    violations = RuleIdCheck(PREFIXES, REFERENCES_GLOB).run(Repo(tmp_path))

    assert violations == [
        Violation(Path("skills/build/SKILL.md"), None, "rule-ids", "file is not valid UTF-8")
    ]


def test_citations_of_an_unreadable_reference_are_not_reported_as_undefined(tmp_path):
    write_tree(
        tmp_path,
        {TESTING: "- **TEST-1** One.\n", "skills/build/SKILL.md": "See CC-1 and TEST-9.\n"},
    )
    (tmp_path / CLEAN_CODE).write_bytes(b"\xff\xfe")

    violations = RuleIdCheck(PREFIXES, REFERENCES_GLOB).run(Repo(tmp_path))

    assert violations == [
        Violation(Path(CLEAN_CODE), None, "rule-ids", "file is not valid UTF-8"),
        Violation(Path("skills/build/SKILL.md"), 1, "rule-ids", "TEST-9 is not defined anywhere"),
    ]


@pytest.mark.parametrize("citation", ["CC-7", "_CC-7_", "*CC-7*", "(CC-7)", "`CC-7`"])
def test_undefined_id_is_reported_however_the_citation_is_wrapped(tmp_path, citation):
    files = {CLEAN_CODE: "- **CC-1** One.\n", "skills/build/SKILL.md": f"See {citation}.\n"}

    assert messages(run_check(tmp_path, files)) == ["CC-7 is not defined anywhere"]
