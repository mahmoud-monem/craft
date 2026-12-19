from pathlib import Path

from checker.checks.required_files import RequiredFilesCheck
from checker.model import Violation
from checker.repo import Repo
from tests.checker.tree import write_tree


def test_all_required_files_present_gives_no_violations(tmp_path):
    write_tree(tmp_path, {"README.md": "", "rules/AGENTS.md": ""})
    check = RequiredFilesCheck([Path("README.md"), Path("rules/AGENTS.md")])

    assert check.run(Repo(tmp_path)) == []


def test_missing_required_file_is_reported_with_its_path(tmp_path):
    write_tree(tmp_path, {"README.md": ""})
    check = RequiredFilesCheck([Path("README.md"), Path("rules/AGENTS.md")])

    assert check.run(Repo(tmp_path)) == [
        Violation(Path("rules/AGENTS.md"), None, "required-files", "required file is missing")
    ]


def test_required_file_that_is_a_directory_is_reported_as_missing(tmp_path):
    write_tree(tmp_path, {"rules/AGENTS.md/inner.md": ""})
    check = RequiredFilesCheck([Path("rules/AGENTS.md")])

    assert check.run(Repo(tmp_path)) == [
        Violation(Path("rules/AGENTS.md"), None, "required-files", "required file is missing")
    ]


def test_empty_requirement_list_gives_no_violations(tmp_path):
    assert RequiredFilesCheck([]).run(Repo(tmp_path)) == []
