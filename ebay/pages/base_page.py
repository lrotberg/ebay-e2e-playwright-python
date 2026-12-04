"""The base page: what every page object shares."""

import allure
from playwright.sync_api import Locator, Page


class BasePage:
    """Hold the Playwright page and look up elements by XPath.

    Each subclass keeps its locators as private class constants and exposes
    actions and reads, never raw locators. Waiting is left to Playwright's
    auto-waiting and to the timeouts set from the profile in ``tests/conftest.py``.

    Args:
        page: The Playwright page this object drives.

    Example:
        >>> home = HomePage(page)  # any subclass
    """

    def __init__(self, page: Page) -> None:
        self.page = page

    def _xpath(self, xpath: str) -> Locator:
        """Return a locator for an XPath expression on this page."""
        return self.page.locator(f"xpath={xpath}")

    def _click_and_wait_for_new_address(self, target: Locator) -> None:
        """Click ``target`` and wait until the page's address changes.

        Used for clicks that load a new results page (Next, the price filter), so
        the caller never reads the old page by mistake.
        """
        old_url = self.page.url
        target.click()
        self.page.wait_for_url(lambda url: url != old_url)

    def attach_screenshot(self, name: str, full_page: bool = False) -> None:
        """Attach a screenshot to the Allure report.

        Args:
            name: Title of the attachment in the report.
            full_page: Capture the whole scrollable page, not only the visible part.
        """
        allure.attach(self.page.screenshot(full_page=full_page), name=name, attachment_type=allure.attachment_type.PNG)
