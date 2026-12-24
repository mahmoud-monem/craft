from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Span:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError(f"span ends at {self.end} before it starts at {self.start}")

    @property
    def hours(self) -> float:
        return (self.end - self.start) / timedelta(hours=1)


@dataclass(frozen=True, init=False)
class Timeline:
    spans: tuple[Span, ...]

    def __init__(self, spans: Iterable[Span] = ()) -> None:
        object.__setattr__(self, "spans", _merged(spans))

    @property
    def hours(self) -> float:
        return sum((span.hours for span in self.spans), 0.0)

    def union(self, other: Timeline) -> Timeline:
        return Timeline((*self.spans, *other.spans))

    def minus(self, other: Timeline) -> Timeline:
        return Timeline(
            piece for span in self.spans for piece in _pieces_outside(span, other.spans)
        )

    def within(self, window: Span) -> Timeline:
        return Timeline(
            Span(max(span.start, window.start), min(span.end, window.end))
            for span in self.spans
            if span.start < window.end and span.end > window.start
        )


def _merged(spans: Iterable[Span]) -> tuple[Span, ...]:
    merged: list[Span] = []
    lasting = (span for span in spans if span.start < span.end)
    for span in sorted(lasting, key=lambda span: span.start):
        if merged and span.start <= merged[-1].end:
            merged[-1] = Span(merged[-1].start, max(merged[-1].end, span.end))
        else:
            merged.append(span)
    return tuple(merged)


def _pieces_outside(span: Span, holes: Sequence[Span]) -> Iterator[Span]:
    """Yield what is left of the span; the holes are sorted and do not touch."""
    start = span.start
    for hole in holes:
        if hole.end <= start or hole.start >= span.end:
            continue
        if hole.start > start:
            yield Span(start, hole.start)
        start = hole.end
    if start < span.end:
        yield Span(start, span.end)
