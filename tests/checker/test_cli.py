from pathlib import Path

from checker.__main__ import main
from checker.model import Violation
from tests.checker.stubs import StubCheck


def builder_of(*violations: Violation):
    return lambda: [StubCheck(list(violations))]


def test_clean_tree_exits_zero_and_prints_nothing(tmp_path, capsys):
    (tmp_path / "a.md").write_text("# A\n")
    stub = StubCheck()

    exit_code = main([str(tmp_path)], lambda: [stub])

    assert exit_code == 0
    assert capsys.readouterr().out == ""
    assert stub.seen_files == [Path("a.md")]


def test_violation_exits_one_and_prints_path_line_rule_message(tmp_path, capsys):
    found = Violation(Path("skills/a.md"), 7, "rule-x", "too long")

    exit_code = main([str(tmp_path)], builder_of(found))

    assert exit_code == 1
    assert capsys.readouterr().out == "skills/a.md:7: rule-x: too long\n"


def test_violation_without_line_prints_path_rule_message(tmp_path, capsys):
    found = Violation(Path("a.md"), None, "rule-x", "missing")

    main([str(tmp_path)], builder_of(found))

    assert capsys.readouterr().out == "a.md: rule-x: missing\n"


def test_missing_path_argument_exits_two(capsys):
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err.lower()


def test_two_arguments_exit_two(tmp_path, capsys):
    assert main([str(tmp_path), str(tmp_path)]) == 2
    assert "usage" in capsys.readouterr().err.lower()


def test_nonexistent_path_exits_two_with_message(tmp_path, capsys):
    assert main([str(tmp_path / "missing")]) == 2
    assert "not a directory" in capsys.readouterr().err


def test_file_path_exits_two_with_message(tmp_path, capsys):
    file_path = tmp_path / "a.md"
    file_path.write_text("")

    assert main([str(file_path)]) == 2
    assert "not a directory" in capsys.readouterr().err
