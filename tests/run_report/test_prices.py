import pytest
from run_report.prices import LIST_PRICES

from tests.run_report.builders import make_request


@pytest.mark.parametrize(
    ("kind", "cost"),
    [
        ("input", 2.0),
        ("cache_write_5m", 2.5),
        ("cache_write_1h", 4.0),
        ("cache_read", 0.1),
        ("output", 10.0),
    ],
)
def test_each_token_kind_has_its_own_price_per_million(kind, cost):
    request = make_request("claude-sonnet-5-6", **{kind: 1_000_000})

    assert LIST_PRICES.cost_of(request) == pytest.approx(cost)


def test_haiku_request_of_100_000_input_tokens_has_the_short_price():
    request = make_request("claude-haiku-5-5", input=100_000, output=1_000_000)

    assert LIST_PRICES.cost_of(request) == pytest.approx(0.51)


def test_haiku_request_of_100_001_input_tokens_has_the_long_price():
    request = make_request("claude-haiku-5-5", input=100_001, output=1_000_000)

    assert LIST_PRICES.cost_of(request) == pytest.approx(2.5500005)


def test_cached_tokens_count_towards_the_long_request_limit():
    request = make_request(
        "claude-haiku-5-5",
        input=40_000,
        cache_write_5m=30_000,
        cache_write_1h=20_000,
        cache_read=10_001,
    )

    assert LIST_PRICES.cost_of(request) == pytest.approx(0.05925005)


def test_output_tokens_do_not_count_towards_the_long_request_limit():
    request = make_request("claude-haiku-5-5", output=1_000_000)

    assert LIST_PRICES.cost_of(request) == pytest.approx(0.50)


def test_model_that_is_not_listed_has_no_cost():
    request = make_request("claude-unknown-1", input=1_000_000)

    assert LIST_PRICES.cost_of(request) is None


def test_request_without_tokens_costs_nothing():
    request = make_request("claude-sonnet-5-6")

    assert LIST_PRICES.cost_of(request) == 0.0
