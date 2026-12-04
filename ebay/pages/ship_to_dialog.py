"""The "Are you shipping to…?" popup eBay opens at random moments."""

import logging

from ebay.pages.base_page import BasePage

logger = logging.getLogger(__name__)


class ShipToDialog(BasePage):
    """eBay's ship-to location popup, closed automatically whenever it covers the page.

    eBay opens it at a random moment, on any page, and while it is open it catches
    every click, so a step fails at random (decision 23). Playwright's locator
    handler closes it before any action it blocks.

    Example:
        >>> ShipToDialog(page).close_whenever_shown()
    """

    _DIALOG = "//div[@role='dialog'][@aria-modal='true'][contains(@class,'address-dialog')]"
    """The modal address dialog; the class names what the dialog is for."""

    _CLOSE_BUTTON = ".//button[contains(@class,'lightbox-dialog__close')]"
    """The X button. Its ``aria-label`` is missing while the dialog loads, so the class is used."""

    def close_whenever_shown(self) -> None:
        """Register a handler that closes the popup whenever it blocks an action on this page."""
        dialog = self._xpath(self._DIALOG)

        def close() -> None:
            dialog.locator(f"xpath={self._CLOSE_BUTTON}").click()
            logger.info("closed eBay's ship-to popup")

        self.page.add_locator_handler(dialog, close)
