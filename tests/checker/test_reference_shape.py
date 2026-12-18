from pathlib import Path

from checker.checks.reference_shape import ReferenceShapeCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree

REFERENCE = "skills/build/references/clean-code.md"


def run_check(root: Path, files: dict[str, str]) -> list[Violation]:
    write_tree(root, files)
    return ReferenceShapeCheck().run(Repo(root))


def sections(*names: str) -> str:
    return "".join(f"## {name}\n\nbody\n\n" for name in names)


def test_four_sections_in_order_pass(tmp_path):
    files = {REFERENCE: sections("Rules", "Examples", "When not to apply", "Sources")}

    assert run_check(tmp_path, files) == []


def test_missing_section_is_reported_by_name(tmp_path):
    files = {REFERENCE: sections("Rules", "Examples", "Sources")}

    assert run_check(tmp_path, files) == [
        Violation(Path(REFERENCE), None, "reference-shape", "missing section: When not to apply")
    ]


def test_section_out_of_order_is_reported_at_its_line(tmp_path):
    files = {REFERENCE: sections("Examples", "Rules", "When not to apply", "Sources")}

    assert run_check(tmp_path, files) == [
        Violation(Path(REFERENCE), 5, "reference-shape", "section out of order: Rules")
    ]


def test_unexpected_level_two_section_is_reported_at_its_line(tmp_path):
    files = {REFERENCE: sections("Rules", "Examples", "Notes", "When not to apply", "Sources")}

    assert run_check(tmp_path, files) == [
        Violation(Path(REFERENCE), 9, "reference-shape", "unexpected section: Notes")
    ]


def test_deeper_headings_are_free(tmp_path):
    body = "## Rules\n### Naming\n#### Detail\n## Examples\n## When not to apply\n## Sources\n"

    assert run_check(tmp_path, {REFERENCE: body}) == []


def test_core_reference_is_exempt(tmp_path):
    files = {"skills/build/references/core.md": "## Anything\n"}

    assert run_check(tmp_path, files) == []


def test_reference_in_a_subfolder_is_checked(tmp_path):
    files = {"skills/build/references/stacks/react.md": "## Rules\n"}

    assert [v.message for v in run_check(tmp_path, files)] == [
        "missing section: Examples",
        "missing section: When not to apply",
        "missing section: Sources",
    ]


def test_files_outside_the_build_references_are_out_of_scope(tmp_path):
    files = {"skills/debug/references/techniques.md": "## Anything\n"}

    assert run_check(tmp_path, files) == []
