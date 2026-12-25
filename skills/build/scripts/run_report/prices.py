from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

_PRICED_TOKENS = 1_000_000
_LONG_REQUEST_ABOVE = 100_000


@dataclass(frozen=True)
class Tokens:
    input: int
    cache_write_5m: int
    cache_write_1h: int
    cache_read: int
    output: int

    @property
    def all_input(self) -> int:
        return self.input + self.cache_write_5m + self.cache_write_1h + self.cache_read

    def __add__(self, other: Tokens) -> Tokens:
        return Tokens(
            self.input + other.input,
            self.cache_write_5m + other.cache_write_5m,
            self.cache_write_1h + other.cache_write_1h,
            self.cache_read + other.cache_read,
            self.output + other.output,
        )


@dataclass(frozen=True)
class Request:
    model: str
    tokens: Tokens


@dataclass(frozen=True, kw_only=True)
class Price:
    """US dollars per million tokens of each kind."""

    input: float
    cache_write_5m: float
    cache_write_1h: float
    cache_read: float
    output: float

    def cost_of(self, tokens: Tokens) -> float:
        return (
            tokens.input * self.input
            + tokens.cache_write_5m * self.cache_write_5m
            + tokens.cache_write_1h * self.cache_write_1h
            + tokens.cache_read * self.cache_read
            + tokens.output * self.output
        ) / _PRICED_TOKENS


@dataclass(frozen=True)
class ModelPrice:
    standard: Price
    long_request: Price | None = None

    def for_request(self, tokens: Tokens) -> Price:
        if self.long_request and tokens.all_input > _LONG_REQUEST_ABOVE:
            return self.long_request
        return self.standard


@dataclass(frozen=True)
class PriceList:
    read_on: date
    prices: Mapping[str, ModelPrice]

    def cost_of(self, request: Request) -> float | None:
        model_price = self.prices.get(request.model)
        if model_price is None:
            return None
        return model_price.for_request(request.tokens).cost_of(request.tokens)


_OPUS = ModelPrice(
    Price(
        input=4,
        cache_write_5m=5,
        cache_write_1h=8,
        cache_read=0.20,
        output=20,
    )
)
_SONNET = ModelPrice(
    Price(
        input=2,
        cache_write_5m=2.50,
        cache_write_1h=4,
        cache_read=0.10,
        output=10,
    )
)
_HAIKU = ModelPrice(
    standard=Price(
        input=0.10,
        cache_write_5m=0.125,
        cache_write_1h=0.20,
        cache_read=0.01,
        output=0.50,
    ),
    long_request=Price(
        input=0.50,
        cache_write_5m=0.625,
        cache_write_1h=1,
        cache_read=0.05,
        output=2.50,
    ),
)

LIST_PRICES = PriceList(
    read_on=date(2026, 12, 24),
    prices={
        "claude-opus-5-6": _OPUS,
        "claude-opus-5-5": _OPUS,
        "claude-sonnet-5-6": _SONNET,
        "claude-sonnet-5-5": _SONNET,
        "claude-haiku-5-5": _HAIKU,
        "claude-fable-5-2": ModelPrice(
            Price(
                input=8,
                cache_write_5m=10,
                cache_write_1h=16,
                cache_read=0.20,
                output=40,
            )
        ),
    },
)
