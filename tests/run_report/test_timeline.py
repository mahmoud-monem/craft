from datetime import datetime

import pytest
from run_report.timeline import Span, Timeline


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 24, hour, minute)


def test_timeline_without_spans_is_empty():
    timeline = Timeline()

    assert timeline.spans == ()


def test_timeline_of_one_span_holds_it():
    timeline = Timeline([Span(at(9), at(10))])

    assert timeline.spans == (Span(at(9), at(10)),)


def test_spans_apart_stay_separate_in_time_order():
    timeline = Timeline([Span(at(11), at(12)), Span(at(9), at(10))])

    assert timeline.spans == (Span(at(9), at(10)), Span(at(11), at(12)))


def test_overlapping_spans_become_one():
    timeline = Timeline([Span(at(9), at(11)), Span(at(10), at(12))])

    assert timeline.spans == (Span(at(9), at(12)),)


def test_touching_spans_become_one():
    timeline = Timeline([Span(at(9), at(10)), Span(at(10), at(11))])

    assert timeline.spans == (Span(at(9), at(11)),)


def test_span_inside_another_adds_nothing():
    timeline = Timeline([Span(at(9), at(12)), Span(at(10), at(11))])

    assert timeline.spans == (Span(at(9), at(12)),)


def test_the_same_span_twice_counts_once():
    timeline = Timeline([Span(at(9), at(10)), Span(at(9), at(10))])

    assert timeline.spans == (Span(at(9), at(10)),)


def test_span_without_length_is_left_out():
    timeline = Timeline([Span(at(9), at(9))])

    assert timeline.spans == ()


def test_span_that_ends_before_it_starts_is_refused():
    with pytest.raises(ValueError, match="before it starts"):
        Span(at(10), at(9, 59))


def test_hours_of_ninety_minutes_is_one_and_a_half():
    span = Span(at(9), at(10, 30))

    assert span.hours == 1.5


def test_hours_of_a_timeline_add_up_its_spans():
    timeline = Timeline([Span(at(9), at(10)), Span(at(11), at(11, 30))])

    assert timeline.hours == 1.5


def test_union_merges_the_spans_of_both_timelines():
    morning = Timeline([Span(at(9), at(11))])
    noon = Timeline([Span(at(10), at(12)), Span(at(14), at(15))])

    union = morning.union(noon)

    assert union.spans == (Span(at(9), at(12)), Span(at(14), at(15)))


def test_minus_cuts_a_span_in_two():
    working = Timeline([Span(at(9), at(12))])

    rest = working.minus(Timeline([Span(at(10), at(11))]))

    assert rest.spans == (Span(at(9), at(10)), Span(at(11), at(12)))


def test_minus_removes_a_span_that_is_covered_whole():
    working = Timeline([Span(at(10), at(11))])

    rest = working.minus(Timeline([Span(at(9), at(12))]))

    assert rest.spans == ()


def test_minus_keeps_a_span_that_the_other_misses():
    working = Timeline([Span(at(9), at(10))])

    rest = working.minus(Timeline([Span(at(11), at(12))]))

    assert rest.spans == (Span(at(9), at(10)),)


def test_minus_of_an_empty_timeline_changes_nothing():
    working = Timeline([Span(at(9), at(10))])

    rest = working.minus(Timeline())

    assert rest.spans == (Span(at(9), at(10)),)


def test_minus_cuts_every_hole_out_of_one_span():
    working = Timeline([Span(at(9), at(14))])
    breaks = Timeline([Span(at(10), at(11)), Span(at(12), at(13))])

    rest = working.minus(breaks)

    assert rest.spans == (Span(at(9), at(10)), Span(at(11), at(12)), Span(at(13), at(14)))


def test_minus_itself_leaves_nothing():
    working = Timeline([Span(at(9), at(10)), Span(at(11), at(12))])

    rest = working.minus(working)

    assert rest.spans == ()


def test_within_cuts_spans_that_cross_an_edge():
    working = Timeline([Span(at(8), at(10)), Span(at(11), at(13))])

    inside = working.within(Span(at(9), at(12)))

    assert inside.spans == (Span(at(9), at(10)), Span(at(11), at(12)))


def test_within_leaves_out_spans_outside_the_edges():
    working = Timeline([Span(at(8), at(9)), Span(at(12), at(13))])

    inside = working.within(Span(at(9), at(12)))

    assert inside.spans == ()
