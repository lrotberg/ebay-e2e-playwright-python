"""Unit tests for ItemCollector: the price cap, the range rule, the currency check and the limit."""

from decimal import Decimal

import allure
import pytest

from ebay.models.search_result import SearchResult
from ebay.services.item_collector import CurrencyMismatchError, ItemCollector

pytestmark = [pytest.mark.unit, allure.feature("Item collector")]


def card(number: int, price_text: str) -> SearchResult:
    """Build a result card with a unique item URL."""
    return SearchResult(f"https://www.ebay.com/itm/{number}", price_text)


@pytest.mark.parametrize(
    ("price_text", "kept"),
    [
        pytest.param("ILS 99.99", True, id="under-cap"),
        pytest.param("ILS 100.00", True, id="equal-to-cap"),
        pytest.param("ILS 100.01", False, id="one-cent-over"),
        pytest.param("ILS 20.00 to ILS 100.00", True, id="range-within-cap"),
        pytest.param("ILS 20.00 to ILS 100.01", False, id="range-high-end-over"),
        pytest.param("Free", False, id="unreadable-price"),
    ],
)
def test_item_is_kept_only_when_its_highest_price_fits(price_text: str, kept: bool) -> None:
    collector = ItemCollector(Decimal("100.00"), limit=5)

    assert collector.offer(card(1, price_text)) is kept
    assert collector.urls == ([card(1, price_text).url] if kept else [])


def test_collection_stops_at_limit() -> None:
    collector = ItemCollector(Decimal("100"), limit=2)

    kept = [collector.offer(card(n, "ILS 10.00")) for n in range(1, 4)]

    assert kept == [True, True, False]
    assert collector.is_full
    assert collector.urls == [card(1, "").url, card(2, "").url]


def test_repeated_item_and_missing_link_are_skipped() -> None:
    collector = ItemCollector(Decimal("100"), limit=5)

    assert collector.offer(card(1, "ILS 10.00"))
    assert not collector.offer(card(1, "ILS 10.00"))
    assert not collector.offer(SearchResult("", "ILS 10.00"))
    assert collector.urls == [card(1, "").url]


def test_prices_in_another_currency_fail_clearly() -> None:
    collector = ItemCollector(Decimal("100"), limit=5)
    collector.offer(card(1, "ILS 10.00"))

    with pytest.raises(CurrencyMismatchError, match="priced in USD, earlier results in ILS"):
        collector.offer(card(2, "$10.00"))
    assert collector.currency == "ILS"


def test_skipped_price_still_sets_the_currency() -> None:
    collector = ItemCollector(Decimal("100"), limit=5)

    collector.offer(card(1, "ILS 500.00"))

    assert collector.urls == []
    assert collector.currency == "ILS"


def test_limit_below_one_is_rejected() -> None:
    with pytest.raises(ValueError, match="limit must be at least 1"):
        ItemCollector(Decimal("100"), limit=0)
