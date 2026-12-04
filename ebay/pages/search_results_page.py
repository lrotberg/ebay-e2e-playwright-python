"""The search results page: the price filter, the result cards and paging."""

from decimal import Decimal

import allure
from playwright.sync_api import expect

from ebay.models.search_result import SearchResult
from ebay.pages.base_page import BasePage


class SearchResultsPage(BasePage):
    """One page of eBay search results.

    The locators are explained in decisions 19 and 20 in ``docs/DECISIONS.md``.

    Example:
        >>> results.show_buy_it_now_only()
        >>> results.apply_max_price(Decimal("220"))
        >>> items = results.read_results()
        >>> if results.has_next_page():
        ...     results.go_to_next_page()
    """

    _RESULTS_HEADING = "//h1[contains(@class,'count-heading')]"
    """Shown on every results page, also for 0 results, so it is what loading waits for."""

    _RESULTS_LIST = "//ul[contains(@class,'srp-results')]"
    _ITEM_CARD = f"{_RESULTS_LIST}/li[@data-listingid]"
    """Real items only: the hidden "Shop on eBay" placeholders are outside the results list."""

    _FEWER_WORDS_DIVIDER = "li[contains(@class,'REWRITE_START')]"
    """The "Results matching fewer words" row; cards after it match only part of the query."""

    _EXACT_MATCH_CARD = f"{_ITEM_CARD}[not(preceding-sibling::{_FEWER_WORDS_DIVIDER})]"
    _ITEM_LINK = ".//a[contains(@href,'/itm/')]"
    _ITEM_PRICE = ".//span[contains(@class,'s-card__price')]"
    """No attribute with meaning exists. A range spans three of these: low, "to", high."""

    _MAX_PRICE_BOX = "//input[starts-with(@aria-label,'Maximum Value')][@type='text']"
    """``starts-with`` so the label's currency ("in ILS", "in USD") does not matter."""

    _PRICE_FILTER_BUTTON = "//button[@title='Submit price range']"
    """Pressing Enter in the price box does not submit it; this button does."""

    _BUY_IT_NOW = "(//a[contains(@href,'LH_BIN=1')])[1]"
    """The "Buy It Now" format tab. ``LH_BIN`` is the parameter the server reads; auctions drop out."""

    _NEXT_PAGE = "//a[@type='next']"
    """A link only when a next page exists; on the last page it is a disabled button."""

    def wait_until_loaded(self) -> None:
        """Wait for the results heading, then for the page's scripts to finish loading.

        A fresh browser may first pass through eBay's automatic check page, which
        redirects back by itself; the heading appears only on the results page.
        Typing before the scripts load can be lost: the price filter's button then
        stays disabled (decision 21).
        """
        expect(self._xpath(self._RESULTS_HEADING)).to_be_visible()
        self.page.wait_for_load_state("load")

    @allure.step("Show Buy It Now items only")
    def show_buy_it_now_only(self) -> None:
        """Switch the results to the Buy It Now format, so every item can go into the cart."""
        self._click_and_wait_for_new_address(self._xpath(self._BUY_IT_NOW))
        self.wait_until_loaded()

    def has_price_filter(self) -> bool:
        """Whether the page offers the min/max price filter."""
        return self._xpath(self._MAX_PRICE_BOX).count() > 0

    def apply_max_price(self, max_price: Decimal) -> None:
        """Type ``max_price`` into the filter's max box and submit it.

        Args:
            max_price: Highest price, in the currency the page displays.
        """
        with allure.step(f"Filter prices up to {max_price}"):
            self._xpath(self._MAX_PRICE_BOX).fill(str(max_price))
            button = self._xpath(self._PRICE_FILTER_BUTTON)
            expect(button).to_be_enabled()
            self._click_and_wait_for_new_address(button)
            self.wait_until_loaded()

    @allure.step("Read the result cards (exact matches only: {exact_match})")
    def read_results(self, exact_match: bool = True) -> list[SearchResult]:
        """Read the link and price text of each result card, in page order.

        Args:
            exact_match: When ``True``, skip the cards eBay lists under "Results
                matching fewer words". When ``False``, read every card.

        Returns:
            The cards on this page. Empty when there are none.
        """
        cards = self._xpath(self._EXACT_MATCH_CARD if exact_match else self._ITEM_CARD)
        results = []
        for card in cards.all():
            href = card.locator(f"xpath={self._ITEM_LINK}").first.get_attribute("href") or ""
            price_text = " ".join(card.locator(f"xpath={self._ITEM_PRICE}").all_inner_texts())
            results.append(SearchResult(url=href.split("?")[0], price_text=price_text))
        return results

    def has_next_page(self) -> bool:
        """Whether a Next link exists."""
        return self._xpath(self._NEXT_PAGE).count() > 0

    @allure.step("Go to the next results page")
    def go_to_next_page(self) -> None:
        """Click Next and wait for the new page's results."""
        self._click_and_wait_for_new_address(self._xpath(self._NEXT_PAGE))
        self.wait_until_loaded()
