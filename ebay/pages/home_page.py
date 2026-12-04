"""The eBay home page: the starting point of the flow and its search box."""

import allure

from ebay.pages.base_page import BasePage
from ebay.pages.search_results_page import SearchResultsPage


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

        Returns:
            This page, so calls can be chained.
        """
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
