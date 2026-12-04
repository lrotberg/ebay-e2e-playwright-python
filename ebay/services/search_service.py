"""The search service: the brief's ``search_items_by_name_under_price`` flow."""

import logging
from decimal import Decimal

import allure
from playwright.sync_api import Page

from ebay.pages.home_page import HomePage
from ebay.services.item_collector import ItemCollector
from ebay.utils.money import to_decimal

logger = logging.getLogger(__name__)


class SearchService:
    """Search eBay and collect item URLs under a price cap, walking result pages with Next.

    The service drives the page objects; which items it keeps is decided by
    :class:`~ebay.services.item_collector.ItemCollector`.

    Args:
        page: The Playwright page to drive.
        max_pages: Most result pages to read, from the ``max_pages`` setting.

    Example:
        >>> urls = SearchService(page, max_pages=5).search_items_by_name_under_price("shoes", 220, 5)
    """

    def __init__(self, page: Page, max_pages: int) -> None:
        self.page = page
        self.max_pages = max_pages

    def search_items_by_name_under_price(
        self, query: str, max_price: Decimal | int | float, limit: int = 5, exact_match: bool = True
    ) -> list[str]:
        """Search for ``query`` and collect up to ``limit`` URLs priced at or under ``max_price``.

        Steps: open the home page and search, keep Buy It Now items only, set the
        page's max price filter, then read each page's cards and click Next until
        ``limit`` URLs are collected, there is no Next, or ``max_pages`` pages were read.
        The page's filter is checked again in code: a range is kept only when its
        highest price fits (decision 22).

        Args:
            query: Text to search for.
            max_price: Highest accepted item price, in the currency eBay displays.
            limit: Most URLs to return. At least 1.
            exact_match: When ``True``, skip the results eBay lists under "Results
                matching fewer words" (decision 20).

        Returns:
            Item URLs in result order. May be shorter than ``limit``, or empty.

        Raises:
            ValueError: When ``max_price`` is not a number or ``limit`` is below 1.
            CurrencyMismatchError: When result prices come in more than one currency.
        """
        cap = to_decimal(max_price)
        if cap is None:
            raise ValueError(f"max_price must be a number, got {max_price!r}")
        collector = ItemCollector(cap, limit)
        with allure.step(f"Search {query!r} for up to {limit} items at or under {cap}"):
            return self._collect(query, collector, exact_match)

    def _collect(self, query: str, collector: ItemCollector, exact_match: bool) -> list[str]:
        """Run the search and feed every result card to ``collector`` until it is full or the pages run out."""
        cap = collector.max_price
        results = HomePage(self.page).open().search(query)
        results.show_buy_it_now_only()
        if results.has_price_filter():
            results.apply_max_price(cap)
        else:
            logger.warning("the page has no price filter; every card is checked in code only")

        for page_number in range(1, self.max_pages + 1):
            cards = results.read_results(exact_match)
            logger.info("page %d: %d cards", page_number, len(cards))
            for card in cards:
                collector.offer(card)
            if collector.is_full or not results.has_next_page():
                break
            if page_number == self.max_pages:
                logger.info("stopped at the page cap (%d pages)", self.max_pages)
                break
            results.go_to_next_page()

        logger.info("collected %d of %d items for %r, currency %s", len(collector.urls), collector.limit, query, collector.currency or "none seen")
        allure.attach("\n".join(collector.urls) or "(none)", name="Collected item URLs", attachment_type=allure.attachment_type.TEXT)
        return collector.urls
