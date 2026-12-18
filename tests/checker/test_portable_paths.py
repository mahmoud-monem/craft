from pathlib import Path

import pytest

from checker.checks.portable_paths import PortablePathCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree


def run_check(root: Path, files: dict[str, str]) -> list[Violation]:
    write_tree(root, files)
    return PortablePathCheck().run(Repo(root))


@pytest.mark.parametrize(
    ("text", "flagged"),
    [
        ("/Users/mo/work", "/Users/mo"),
        ("/home/mo/work", "/home/mo"),
        ("C:\\Users\\mo\\work", "C:\\Users\\mo"),
        ("c:\\Users\\mo", "c:\\Users\\mo"),
    ],
)
def test_machine_specific_path_is_reported_with_its_line_number(tmp_path, text, flagged):
    violations = run_check(tmp_path, {"a.md": f"fine\nsee {text} here\n"})

    assert violations == [
        Violation(Path("a.md"), 2, "portable-paths", f"machine-specific path: {flagged}")
    ]


def test_path_inside_a_code_fence_is_reported(tmp_path):
    violations = run_check(tmp_path, {"a.md": "```\ncd /Users/mo\n```\n"})

    assert [violation.line for violation in violations] == [2]


def test_json_files_are_checked(tmp_path):
    violations = run_check(tmp_path, {"plugin.json": '{"dir": "/home/mo"}\n'})

    assert [violation.path for violation in violations] == [Path("plugin.json")]


def test_two_paths_on_one_line_are_both_reported(tmp_path):
    violations = run_check(tmp_path, {"a.md": "/Users/a and /home/b\n"})

    assert len(violations) == 2


@pytest.mark.parametrize("text", ["~/work/x", "%USERPROFILE%\\x", "src/home/x", "/Users/", "/etc/x"])
def test_portable_or_unrelated_text_passes(tmp_path, text):
    assert run_check(tmp_path, {"a.md": f"{text}\n"}) == []


@pytest.mark.parametrize("folder", ["docs/dev", "tests"])
def test_files_under_docs_and_tests_are_out_of_scope(tmp_path, folder):
    assert run_check(tmp_path, {f"{folder}/a.md": "/Users/mo\n"}) == []


def test_other_file_types_are_out_of_scope(tmp_path):
    assert run_check(tmp_path, {"a.py": "/Users/mo\n"}) == []


def test_file_that_is_not_utf8_is_a_violation(tmp_path):
    (tmp_path / "a.md").write_bytes(b"\xff\xfe\n")

    violations = PortablePathCheck().run(Repo(tmp_path))

    assert [violation.message for violation in violations] == ["file is not valid UTF-8"]
