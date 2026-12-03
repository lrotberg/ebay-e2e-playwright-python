"""Unit tests for ShoppingScenario: valid input is stored exactly, invalid input is rejected."""

from decimal import Decimal
from typing import Any

import allure
import pytest

from ebay.models.scenario import ShoppingScenario

pytestmark = [pytest.mark.unit, allure.feature("Scenario model")]


def make_scenario(**overrides: Any) -> ShoppingScenario:
    """Build a valid scenario, replacing only the fields under test."""
    fields = {"name": "a", "query": "shoes", "max_price": 10, "limit": 5}
    return ShoppingScenario(**(fields | overrides))


@pytest.mark.parametrize(
    ("given", "stored"),
    [
        pytest.param(220, Decimal("220.00"), id="whole-number"),
        pytest.param(29.99, Decimal("29.99"), id="float-with-cents"),
        pytest.param(Decimal("5.5"), Decimal("5.50"), id="decimal-one-place"),
        pytest.param(0.01, Decimal("0.01"), id="minimum-one-cent"),
    ],
)
def test_valid_max_price_is_stored_as_decimal_with_two_places(given: Any, stored: Decimal) -> None:
    price = make_scenario(max_price=given).max_price

    assert isinstance(price, Decimal)
    assert price == stored
    assert price.as_tuple().exponent == -2


def test_limit_defaults_to_five() -> None:
    scenario = ShoppingScenario(name="a", query="shoes", max_price=10)

    assert scenario.limit == 5


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        pytest.param({"max_price": 0}, "at least 0.01", id="price-zero"),
        pytest.param({"max_price": -5}, "at least 0.01", id="price-negative"),
        pytest.param({"max_price": 0.001}, "at most 2 decimal places", id="price-below-one-cent"),
        pytest.param({"max_price": 20.123}, "at most 2 decimal places", id="price-three-decimals"),
        pytest.param({"max_price": float("inf")}, "finite", id="price-infinity"),
        pytest.param({"max_price": float("nan")}, "finite", id="price-nan"),
        pytest.param({"max_price": Decimal("1e30")}, "too large", id="price-too-large"),
        pytest.param({"max_price": "220"}, "must be a number", id="price-as-text"),
        pytest.param({"max_price": True}, "must be a number", id="price-boolean"),
        pytest.param({"name": 123}, "name must be non-empty text", id="name-not-text"),
        pytest.param({"name": "  "}, "name must be non-empty text", id="name-blank"),
        pytest.param({"query": ""}, "query must be non-empty text", id="query-empty"),
        pytest.param({"limit": True}, "whole number", id="limit-boolean"),
        pytest.param({"limit": 2.5}, "whole number", id="limit-decimal"),
        pytest.param({"limit": "5"}, "whole number", id="limit-as-text"),
        pytest.param({"limit": 0}, "at least 1", id="limit-zero"),
    ],
)
def test_invalid_field_is_rejected(overrides: dict[str, Any], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        make_scenario(**overrides)
