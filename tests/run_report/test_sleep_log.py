from datetime import UTC, datetime
from pathlib import Path

import pytest
from run_report.sleep_log import asleep_during, read_sleep_log
from run_report.timeline import Span

from tests.run_report.session_files import moment


def line(hour: int, minute: int, kind: str) -> str:
    return f"2026-12-24 {hour:02}:{minute:02}:00 +0000 {kind:<20}\tsome message"


def log(*lines: str) -> str:
    return "".join(f"{each}\n" for each in lines)


def test_one_sleep_lasts_from_its_sleep_line_to_its_wake_line():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "Sleep"),
        line(11, 0, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(11)),)


def test_dark_wake_between_two_sleep_lines_leaves_one_sleep():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "Sleep"),
        line(10, 15, "DarkWake"),
        line(11, 0, "Sleep"),
        line(11, 15, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(11, 15)),)


def test_sleep_with_a_dark_wake_lasts_to_the_wake_line():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "Sleep"),
        line(10, 30, "DarkWake"),
        line(11, 0, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(11)),)


def test_sleep_log_that_ends_in_dark_wake_is_still_asleep():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "Sleep"),
        line(10, 30, "DarkWake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(12)),)


def test_second_sleep_line_does_not_restart_a_sleep():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "Sleep"),
        line(10, 30, "Sleep"),
        line(11, 0, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(11)),)


def test_each_sleep_ends_at_its_own_wake():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "Sleep"),
        line(10, 15, "Wake"),
        line(11, 0, "Sleep"),
        line(11, 15, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(10, 15)), Span(moment(11), moment(11, 15)))


def test_new_start_of_the_power_daemon_ends_a_sleep():
    power_log = log(
        line(8, 0, "Assertions"),
        line(9, 30, "Sleep"),
        line(10, 0, "Start"),
        line(11, 0, "Sleep"),
        line(11, 15, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(9, 30), moment(10)), Span(moment(11), moment(11, 15)))


def test_dark_wake_without_a_sleep_counts_nothing():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "DarkWake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == ()


def test_lines_of_other_kinds_neither_start_nor_end_a_sleep():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "Sleep"),
        line(10, 10, "Assertions"),
        line(10, 20, "Kernel Client Acks"),
        line(10, 30, "Wake Requests"),
        line(10, 40, "SleepAborted"),
        line(11, 0, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(11)),)


@pytest.mark.parametrize(
    ("sleep", "wake", "slept"),
    [
        ((8, 30), (9, 30), (Span(moment(9), moment(9, 30)),)),
        ((11, 30), (12, 30), (Span(moment(11, 30), moment(12)),)),
        ((8, 0), (8, 30), ()),
        ((12, 30), (13, 0), ()),
    ],
    ids=["across-the-start", "across-the-end", "before", "after"],
)
def test_only_sleep_within_the_span_counts(sleep, wake, slept):
    power_log = log(
        line(7, 0, "Assertions"),
        line(*sleep, "Sleep"),
        line(*wake, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == slept


def test_log_that_starts_after_the_span_leaves_the_sleep_unknown():
    power_log = log(
        line(9, 1, "Assertions"),
        line(10, 0, "Sleep"),
        line(11, 0, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep is None


def test_log_that_starts_with_the_span_is_enough():
    power_log = log(
        line(9, 0, "Assertions"),
        line(10, 0, "Sleep"),
        line(11, 0, "Wake"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(11)),)


def test_log_without_a_dated_line_leaves_the_sleep_unknown():
    asleep = asleep_during("", Span(moment(9), moment(12)))

    assert asleep is None


def test_sleep_still_open_at_the_end_of_the_log_lasts_to_the_end_of_the_span():
    power_log = log(
        line(8, 0, "Assertions"),
        line(10, 0, "Sleep"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == (Span(moment(10), moment(12)),)


def test_sleep_that_opens_after_the_span_counts_nothing():
    power_log = log(
        line(8, 0, "Assertions"),
        line(13, 0, "Sleep"),
    )

    asleep = asleep_during(power_log, Span(moment(9), moment(12)))

    assert asleep.spans == ()


@pytest.mark.parametrize(
    ("sleep", "wake"),
    [
        ("2026-10-31 01:30:00 +0300", "2026-10-31 01:30:00 +0200"),
        ("2026-10-30 22:30:00 +0000", "2026-10-30 23:30:00 +0000"),
    ],
    ids=["clock-set-back", "same-offset"],
)
def test_sleep_is_measured_by_the_offset_of_each_line(sleep, wake):
    power_log = log(
        "2026-10-30 12:00:00 +0300 Assertions          \tsome message",
        f"{sleep} Sleep               \tsome message",
        f"{wake} Wake                \tsome message",
    )
    span = Span(datetime(2026, 10, 30, 20, tzinfo=UTC), datetime(2026, 10, 31, 2, tzinfo=UTC))

    asleep = asleep_during(power_log, span)

    assert asleep.hours == 1.0


def put_pmset_on_path(folder: Path, monkeypatch: pytest.MonkeyPatch, script: str) -> None:
    pmset = folder / "pmset"
    pmset.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
    pmset.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder))


def test_sleep_log_is_what_pmset_prints(tmp_path, monkeypatch):
    put_pmset_on_path(tmp_path, monkeypatch, 'echo "asked for $*"')

    power_log = read_sleep_log()

    assert power_log == "asked for -g log\n"


def test_computer_without_pmset_has_no_sleep_log(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))

    power_log = read_sleep_log()

    assert power_log is None


def test_failing_pmset_gives_no_sleep_log(tmp_path, monkeypatch):
    put_pmset_on_path(tmp_path, monkeypatch, "echo half a log; exit 1")

    power_log = read_sleep_log()

    assert power_log is None
