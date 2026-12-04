"""Search tests: each scenario from the data file, and a search that finds nothing."""

import allure
import pytest
from playwright.sync_api import Page

from config.settings import Settings
from ebay.models.scenario import ShoppingScenario
from ebay.services.search_service import SearchService
from ebay.utils.data_loader import load_scenarios

pytestmark = [pytest.mark.e2e, allure.feature("Search")]

ITEM_URL_PREFIX = "https://www.ebay.com/itm/"
"""Every collected URL is an eBay item page."""


@pytest.fixture
def search(page: Page, settings: Settings) -> SearchService:
    """Return a search service on the test's page, with the profile's page cap."""
    return SearchService(page, settings.max_pages)


@pytest.mark.parametrize("scenario", load_scenarios(), ids=lambda s: s.name)
def test_search_collects_item_urls_under_price(search: SearchService, scenario: ShoppingScenario) -> None:
    urls = search.search_items_by_name_under_price(scenario.query, scenario.max_price, scenario.limit)

    assert 0 < len(urls) <= scenario.limit
    assert len(set(urls)) == len(urls), f"duplicate URLs: {urls}"
    assert all(url.startswith(ITEM_URL_PREFIX) for url in urls), urls


def test_search_with_no_results_returns_empty_list(search: SearchService) -> None:
    urls = search.search_items_by_name_under_price("qzxwvjkplm nonexistent item zzqq", 100, 5)

    assert urls == []


def test_search_continues_on_next_page_until_limit(search: SearchService) -> None:
    limit = 61  # eBay shows 60 cards per page, so the 61st URL comes from page 2
    urls = search.search_items_by_name_under_price("shoes", 220, limit)

    assert len(urls) == limit
    assert len(set(urls)) == limit
