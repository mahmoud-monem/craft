import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest
from run_report.dispatch import Role
from run_report.history import HistoryFile
from run_report.prices import Tokens
from run_report.run import Mode
from run_report.run_numbers import Cost, Hours, RunNumbers, Sizes, Tasks, Title
from run_report.timeline import Span

TITLE = Title(repository="shop", plan="checkout")
# A line as the version before wrote it, with no mode and no total of the added lines.
EARLIER_VERSION_LINE = (
    b'{"repository": "shop", "plan": "checkout", "first_day": "2026-12-20",'
    b' "last_day": "2026-12-22", "hours": {"total": 8.0, "agents": 2.0, "asleep": null,'
    b' "waiting": 3.0, "other": 3.0},'
    b' "sizes": {"median": 150.0, "above_cap": 0, "missing": 0}}\n'
)


def make_numbers(fix_rounds: int = 1) -> RunNumbers:
    return RunNumbers(
        period=Span(datetime(2026, 12, 20, 9), datetime(2026, 12, 22, 17)),
        hours=Hours(total=8.0, agents=2.0, asleep=None, waiting=3.0, other=3.0),
        cost=Cost(
            by_role={Role.FIRST_BUILD: 1.5, Role.FIX_ROUND: None},
            main=2.0,
            unpriced_tokens={"claude-new-1": Tokens(1, 2, 3, 4, 5)},
        ),
        tasks=Tasks(
            count=2, reviewed=2, parts=None, passed_first_review=1, fix_rounds=fix_rounds
        ),
        sizes=Sizes(total=None, median=None, above_cap=None, missing=2),
        mode=Mode.SUBAGENTS,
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
            "mode": "subagents",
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
            "tasks": {
                "count": 2,
                "reviewed": 2,
                "parts": None,
                "passed_first_review": 1,
                "fix_rounds": 1,
            },
            "sizes": {"total": None, "median": None, "above_cap": None, "missing": 2},
        }
    ]


@pytest.mark.parametrize(
    "other",
    [
        b'{"repository":"shop",  "plan":"caf\\u00e9", "extra": 1.50}\r\n',
        b'{"repository":"blog",  "plan":"checkout", "extra": 1.50}\r\n',
        EARLIER_VERSION_LINE.replace(b'"shop"', b'"blog"'),
    ],
    ids=["other-plan", "other-repository", "earlier-version"],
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


def test_line_of_the_same_run_without_a_mode_is_replaced(tmp_path):
    path = tmp_path / "runs.jsonl"
    path.write_bytes(EARLIER_VERSION_LINE)

    HistoryFile(path).record(TITLE, make_numbers())

    assert [entry["mode"] for entry in entries(path)] == ["subagents"]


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


SLEEP_KNOWN = Hours(total=8.0, agents=2.0, asleep=1.0, waiting=3.0, other=2.0)
SLEEP_UNKNOWN = Hours(total=8.0, agents=3.0, asleep=None, waiting=3.0, other=2.0)


def measured_twice(tmp_path, earlier: RunNumbers, later: RunNumbers) -> dict:
    """The one line that is left after the run was recorded with each of the two."""
    history = HistoryFile(tmp_path / "runs.jsonl")
    history.record(TITLE, earlier)
    history.record(TITLE, later)
    (entry,) = entries(history.path)
    return entry


def test_known_hours_stay_when_the_time_asleep_is_no_longer_known(tmp_path):
    earlier = replace(make_numbers(), hours=SLEEP_KNOWN)
    later = replace(make_numbers(fix_rounds=4), hours=SLEEP_UNKNOWN)

    entry = measured_twice(tmp_path, earlier, later)

    assert entry["hours"] == {
        "total": 8.0,
        "agents": 2.0,
        "asleep": 1.0,
        "waiting": 3.0,
        "other": 2.0,
    }
    assert entry["tasks"]["fix_rounds"] == 4


def test_known_sizes_stay_when_more_of_them_are_missing_later(tmp_path):
    earlier = replace(make_numbers(), sizes=Sizes(total=300, median=150.0, above_cap=0, missing=0))
    later = replace(make_numbers(), sizes=Sizes(total=None, median=90.0, above_cap=0, missing=1))

    entry = measured_twice(tmp_path, earlier, later)

    assert entry["sizes"] == {"total": 300, "median": 150.0, "above_cap": 0, "missing": 0}


def test_kept_sizes_of_an_earlier_version_have_an_unknown_total(tmp_path):
    path = tmp_path / "runs.jsonl"
    path.write_bytes(EARLIER_VERSION_LINE)
    later = replace(make_numbers(), sizes=Sizes(total=None, median=90.0, above_cap=0, missing=1))

    HistoryFile(path).record(TITLE, later)

    (entry,) = entries(path)
    assert entry["sizes"] == {"total": None, "median": 150.0, "above_cap": 0, "missing": 0}


def test_run_that_has_grown_within_its_last_day_takes_the_later_numbers(tmp_path):
    at_noon = replace(
        make_numbers(),
        hours=Hours(total=2.0, agents=1.0, asleep=0.5, waiting=0.5, other=0.0),
        sizes=Sizes(total=40, median=40, above_cap=0, missing=0),
    )
    in_the_evening = replace(
        make_numbers(),
        hours=Hours(total=8.0, agents=5.0, asleep=None, waiting=2.0, other=1.0),
        tasks=Tasks(
            count=6, reviewed=6, parts=None, passed_first_review=4, fix_rounds=2
        ),
        sizes=Sizes(total=None, median=200, above_cap=1, missing=1),
    )

    entry = measured_twice(tmp_path, at_noon, in_the_evening)

    assert entry["hours"]["total"] == 8.0
    assert entry["sizes"] == {"total": None, "median": 200, "above_cap": 1, "missing": 1}


def test_run_that_has_grown_by_a_day_takes_the_later_numbers(tmp_path):
    earlier = replace(
        make_numbers(), hours=SLEEP_KNOWN, sizes=Sizes(total=300, median=150.0, above_cap=0, missing=0)
    )
    later = replace(
        make_numbers(),
        period=Span(datetime(2026, 12, 20, 9), datetime(2026, 12, 23, 17)),
        hours=replace(SLEEP_UNKNOWN, total=32.0, other=26.0),
        sizes=Sizes(total=None, median=90.0, above_cap=0, missing=1),
    )

    entry = measured_twice(tmp_path, earlier, later)

    assert entry["hours"]["asleep"] is None
    assert entry["sizes"] == {"total": None, "median": 90.0, "above_cap": 0, "missing": 1}


@pytest.mark.parametrize(
    "fields",
    [
        "",
        ', "hours": null, "sizes": null',
        ', "hours": {}, "sizes": {}',
        ', "hours": {"asleep": null}, "sizes": {"missing": null}',
    ],
    ids=["no-fields", "empty-fields", "no-numbers", "unknown-numbers"],
)
def test_earlier_line_without_these_numbers_is_replaced_by_the_later_ones(tmp_path, fields):
    path = tmp_path / "runs.jsonl"
    path.write_text(
        '{"repository": "shop", "plan": "checkout",'
        f' "first_day": "2026-12-20", "last_day": "2026-12-22"{fields}}}\n',
        encoding="utf-8",
    )

    HistoryFile(path).record(TITLE, make_numbers())

    (entry,) = entries(path)
    assert entry["hours"]["asleep"] is None
    assert entry["sizes"] == {"total": None, "median": None, "above_cap": None, "missing": 2}


def test_line_of_a_run_of_unknown_mode_holds_null_for_its_mode(tmp_path):
    path = tmp_path / "runs.jsonl"

    HistoryFile(path).record(TITLE, replace(make_numbers(), mode=None))

    (entry,) = entries(path)
    assert entry["mode"] is None
