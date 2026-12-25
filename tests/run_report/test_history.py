import json
from datetime import datetime
from pathlib import Path

import pytest
from run_report.dispatch import Role
from run_report.history import HistoryFile
from run_report.prices import Tokens
from run_report.run_numbers import Cost, Hours, RunNumbers, Sizes, Tasks, Title
from run_report.timeline import Span

TITLE = Title(repository="shop", plan="checkout")


def make_numbers(fix_rounds: int = 1) -> RunNumbers:
    return RunNumbers(
        period=Span(datetime(2026, 12, 20, 9), datetime(2026, 12, 22, 17)),
        hours=Hours(total=8.0, agents=2.0, asleep=None, waiting=3.0, other=3.0),
        cost=Cost(
            by_role={Role.FIRST_BUILD: 1.5, Role.FIX_ROUND: None},
            main=2.0,
            unpriced_tokens={"claude-new-1": Tokens(1, 2, 3, 4, 5)},
        ),
        tasks=Tasks(count=2, passed_first_review=1, fix_rounds=fix_rounds),
        sizes=Sizes(median=None, above_cap=None, missing=2),
    )


def entries(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_first_run_creates_the_folder_and_holds_its_names_dates_and_numbers(tmp_path):
    path = tmp_path / "craft" / "runs.jsonl"

    HistoryFile(path).record(TITLE, make_numbers())

    assert entries(path) == [
        {
            "repository": "shop",
            "plan": "checkout",
            "first_day": "2026-12-20",
            "last_day": "2026-12-22",
            "hours": {
                "total": 8.0,
                "agents": 2.0,
                "asleep": None,
                "waiting": 3.0,
                "other": 3.0,
            },
            "cost": {
                "prices_read_on": "2026-12-24",
                "main": 2.0,
                "by_role": {"first_build": 1.5, "fix_round": None},
                "unpriced_tokens": {
                    "claude-new-1": {
                        "input": 1,
                        "cache_write_5m": 2,
                        "cache_write_1h": 3,
                        "cache_read": 4,
                        "output": 5,
                    }
                },
            },
            "tasks": {"count": 2, "passed_first_review": 1, "fix_rounds": 1},
            "sizes": {"median": None, "above_cap": None, "missing": 2},
        }
    ]


@pytest.mark.parametrize(
    "other",
    [
        b'{"repository":"shop",  "plan":"caf\\u00e9", "extra": 1.50}\r\n',
        b'{"repository":"blog",  "plan":"checkout", "extra": 1.50}\r\n',
    ],
    ids=["other-plan", "other-repository"],
)
def test_line_of_another_run_stays_the_same_byte_for_byte(tmp_path, other):
    path = tmp_path / "runs.jsonl"
    path.write_bytes(other)

    HistoryFile(path).record(TITLE, make_numbers())

    assert path.read_bytes().startswith(other + b'{"repository": "shop", "plan": "checkout"')


def test_same_run_measured_again_leaves_one_line_with_the_later_numbers(tmp_path):
    path = tmp_path / "runs.jsonl"
    HistoryFile(path).record(TITLE, make_numbers(fix_rounds=1))

    HistoryFile(path).record(TITLE, make_numbers(fix_rounds=4))

    assert [entry["tasks"]["fix_rounds"] for entry in entries(path)] == [4]


@pytest.mark.parametrize(
    "broken",
    [b"not JSON\n", b"[1]\n", b"\n", b"\xff\xfe\n", b'{"repository": "sh'],
    ids=["text", "no-object", "empty", "not-utf-8", "cut-off"],
)
def test_line_that_cannot_be_read_is_kept_on_a_line_of_its_own(tmp_path, broken):
    path = tmp_path / "runs.jsonl"
    path.write_bytes(broken)

    HistoryFile(path).record(TITLE, make_numbers())

    kept, added = path.read_bytes().splitlines()
    assert kept == broken.rstrip(b"\n")
    assert json.loads(added)["plan"] == "checkout"


def test_history_that_cannot_be_replaced_stays_as_it_was_with_no_file_beside_it(
    tmp_path, monkeypatch
):
    path = tmp_path / "runs.jsonl"
    path.write_bytes(b"earlier\n")

    def refuse(source: Path, target: Path) -> None:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "replace", refuse)

    with pytest.raises(PermissionError):
        HistoryFile(path).record(TITLE, make_numbers())

    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == b"earlier\n"


def test_history_in_a_folder_that_cannot_be_written_is_refused(tmp_path):
    folder = tmp_path / "craft"
    folder.mkdir()
    path = folder / "runs.jsonl"
    path.write_bytes(b"earlier\n")
    folder.chmod(0o500)

    try:
        with pytest.raises(PermissionError):
            HistoryFile(path).record(TITLE, make_numbers())
    finally:
        folder.chmod(0o700)

    assert path.read_bytes() == b"earlier\n"
