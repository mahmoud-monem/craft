from pathlib import Path

import pytest

from checker.checks.per_file import collect_each, inspect_each
from checker.markdown import MarkdownParseError
from checker.model import Violation


def found_in(path: Path) -> list[Violation]:
    return [Violation(path, 1, "rule-x", "found")]


def raising(error: Exception):
    def inspect(path: Path) -> list[Violation]:
        raise error

    return inspect


def test_violations_of_every_file_are_collected_in_order():
    paths = [Path("a.md"), Path("b.md")]

    assert inspect_each(paths, "rule-x", found_in) == [*found_in(paths[0]), *found_in(paths[1])]


@pytest.mark.parametrize(
    ("error", "expected_message"),
    [
        (MarkdownParseError("frontmatter block is not terminated"), "frontmatter block is not terminated"),
        (UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte"), "file is not valid UTF-8"),
        (PermissionError(13, "Permission denied"), "file cannot be read: Permission denied"),
    ],
    ids=["markdown-parse-error", "not-utf8", "os-error"],
)
def test_unreadable_content_becomes_a_violation_and_other_files_still_run(error, expected_message):
    broken, fine = Path("broken.md"), Path("fine.md")
    fail = raising(error)

    def inspect(path: Path) -> list[Violation]:
        return found_in(path) if path == fine else fail(path)

    assert inspect_each([broken, fine], "rule-x", inspect) == [
        Violation(broken, None, "rule-x", expected_message),
        *found_in(fine),
    ]


def test_programming_error_propagates():
    with pytest.raises(RuntimeError, match="^bug$"):
        inspect_each([Path("a.md")], "rule-x", raising(RuntimeError("bug")))


def test_collect_each_returns_values_by_path_and_violations_for_unreadable_files():
    broken, fine = Path("broken.md"), Path("fine.md")

    def read(path: Path) -> str:
        if path == broken:
            raise MarkdownParseError("frontmatter block is not terminated")
        return path.name

    assert collect_each([broken, fine], "rule-x", read) == (
        {fine: "fine.md"},
        [Violation(broken, None, "rule-x", "frontmatter block is not terminated")],
    )


def test_collect_each_lets_programming_errors_propagate():
    with pytest.raises(RuntimeError, match="^bug$"):
        collect_each([Path("a.md")], "rule-x", raising(RuntimeError("bug")))
