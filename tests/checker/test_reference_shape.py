from pathlib import Path

import pytest

from checker.checks.reference_shape import ReferenceShapeCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree

REFERENCE = "skills/build/references/clean-code.md"
CORE = Path("skills/build/references/core.md")
SECTIONS = ("Rules", "Examples", "When not to apply", "Sources")


def run_check(root: Path, files: dict[str, str]) -> list[Violation]:
    write_tree(root, files)
    return ReferenceShapeCheck("skills/build/references/**/*.md", SECTIONS, CORE).run(Repo(root))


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


def test_duplicated_section_is_reported_as_a_duplicate_not_as_out_of_order(tmp_path):
    files = {REFERENCE: sections("Rules", "Examples", "When not to apply", "Sources", "Rules")}

    assert run_check(tmp_path, files) == [
        Violation(Path(REFERENCE), 17, "reference-shape", "duplicate section: Rules")
    ]


COMPLETE = "## Rules\n## Examples\n## When not to apply\n## Sources\n"


@pytest.mark.parametrize(
    ("heading", "expected_messages"),
    [
        ("## Rules\n", ["duplicate section: Rules"]),
        ("## rules\n", ["unexpected section: rules"]),
        ("##  Notes\n", ["unexpected section: Notes"]),
        ("## Notes ##\n", ["unexpected section: Notes"]),
        ("## Sources ##\n", ["duplicate section: Sources"]),
    ],
)
def test_extra_heading_forms_are_judged_by_their_cleaned_text(tmp_path, heading, expected_messages):
    files = {REFERENCE: COMPLETE + heading}

    assert [violation.message for violation in run_check(tmp_path, files)] == expected_messages


def test_reference_that_is_not_utf8_becomes_a_violation(tmp_path):
    (tmp_path / REFERENCE).parent.mkdir(parents=True)
    (tmp_path / REFERENCE).write_bytes(b"\xff\xfe")

    assert ReferenceShapeCheck("skills/build/references/**/*.md", SECTIONS, CORE).run(
        Repo(tmp_path)
    ) == [Violation(Path(REFERENCE), None, "reference-shape", "file is not valid UTF-8")]


def test_reference_with_unterminated_frontmatter_becomes_a_violation(tmp_path):
    files = {REFERENCE: "---\nname: x\n" + COMPLETE}

    assert run_check(tmp_path, files) == [
        Violation(Path(REFERENCE), None, "reference-shape", "frontmatter block is not terminated")
    ]
