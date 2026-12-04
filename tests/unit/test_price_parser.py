"""Unit tests for parse_price: the price formats eBay displays, and text that is not a price."""

from decimal import Decimal

import allure
import pytest

from ebay.models.price import Price
from ebay.utils.price_parser import PriceParseError, parse_price

pytestmark = [pytest.mark.unit, allure.feature("Price parser")]


@pytest.mark.parametrize(
    ("text", "low", "high", "currency"),
    [
        pytest.param("ILS 452.18", "452.18", "452.18", "ILS", id="code-and-amount"),
        pytest.param("ILS 1,327.68", "1327.68", "1327.68", "ILS", id="thousands-comma"),
        pytest.param("ILS 12,345,678.90", "12345678.90", "12345678.90", "ILS", id="several-commas"),
        pytest.param("ILS 0.99", "0.99", "0.99", "ILS", id="under-one"),
        pytest.param("$20.00", "20.00", "20.00", "USD", id="dollar-sign"),
        pytest.param("US $20.00", "20.00", "20.00", "USD", id="us-dollar-sign"),
        pytest.param("$20", "20.00", "20.00", "USD", id="no-decimals"),
        pytest.param("GBP 125.5", "125.50", "125.50", "GBP", id="one-decimal"),
        pytest.param("ILS 313.43 to ILS 369.78", "313.43", "369.78", "ILS", id="range"),
        pytest.param("$20.00 to $45.00", "20.00", "45.00", "USD", id="dollar-range"),
        pytest.param("  ILS 452.18 \n", "452.18", "452.18", "ILS", id="page-whitespace"),
        pytest.param("ILS 27.05\nto\nILS 89.65", "27.05", "89.65", "ILS", id="range-split-over-lines"),
    ],
)
def test_price_text_is_parsed(text: str, low: str, high: str, currency: str) -> None:
    assert parse_price(text) == Price(Decimal(low), Decimal(high), currency)


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("", id="empty"),
        pytest.param("Free", id="word"),
        pytest.param("452.18", id="no-currency"),
        pytest.param("ILS", id="no-amount"),
        pytest.param("ILS abc", id="amount-not-a-number"),
        pytest.param("ils 5.00", id="lower-case-code"),
        pytest.param("C $12.50", id="unsupported-dollar-sign"),
        pytest.param("ILS -5.00", id="negative"),
        pytest.param("ILS 1,23.45", id="bad-thousands-group"),
        pytest.param("ILS 1.234", id="three-decimals"),
        pytest.param("ILS 10.00 to", id="range-missing-end"),
        pytest.param("ILS 1 to ILS 2 to ILS 3", id="three-parts"),
    ],
)
def test_text_that_is_not_a_price_is_rejected(text: str) -> None:
    with pytest.raises(PriceParseError, match="not a price|one price or a range"):
        parse_price(text)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("ILS 10.00 to $20.00", "must use one currency", id="mixed-currencies"),
        pytest.param("ILS 50.00 to ILS 20.00", "from low to high", id="range-high-to-low"),
    ],
)
def test_invalid_range_is_rejected(text: str, message: str) -> None:
    with pytest.raises(PriceParseError, match=message):
        parse_price(text)


@pytest.mark.parametrize(
    ("text", "is_range", "shown"),
    [
        pytest.param("ILS 452.18", False, "ILS 452.18", id="single"),
        pytest.param("ILS 313.43 to ILS 369.78", True, "ILS 313.43 to ILS 369.78", id="range"),
        pytest.param("US $20 to $20", False, "USD 20.00", id="equal-ends-are-one-price"),
    ],
)
def test_price_reports_range_and_formats_for_logs(text: str, is_range: bool, shown: str) -> None:
    price = parse_price(text)

    assert price.is_range is is_range
    assert str(price) == shown
