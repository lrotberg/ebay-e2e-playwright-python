"""The eBay home page: the starting point of the flow and its search box."""

import allure

from ebay.pages.base_page import BasePage
from ebay.pages.search_results_page import SearchResultsPage
from ebay.pages.ship_to_dialog import ShipToDialog


class HomePage(BasePage):
    """The eBay home page.

    Example:
        >>> results = HomePage(page).open().search("shoes")
    """

    _SEARCH_BOX = "//input[@name='_nkw']"
    """``_nkw`` is the query parameter the server reads (decision 19)."""

    @allure.step("Open the eBay home page")
    def open(self) -> "HomePage":
        """Go to the configured base URL.

        Also arms the handler that closes eBay's ship-to popup for the rest of the
        flow, since every flow starts here.

        Returns:
            This page, so calls can be chained.
        """
        ShipToDialog(self.page).close_whenever_shown()
        self.page.goto("/")
        return self

    @allure.step('Search for "{query}"')
    def search(self, query: str) -> SearchResultsPage:
        """Type ``query`` into the search box and submit it.

        Args:
            query: Text to search for.

        Returns:
            The results page, once its results heading is shown.
        """
        box = self._xpath(self._SEARCH_BOX)
        box.fill(query)
        box.press("Enter")
        results = SearchResultsPage(self.page)
        results.wait_until_loaded()
        return results
