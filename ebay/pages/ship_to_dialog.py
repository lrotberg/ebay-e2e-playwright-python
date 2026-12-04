"""The "Are you shipping to…?" popup eBay opens at random moments."""

import logging

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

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

    _CLOSE_ATTEMPTS = 3
    _CLOSE_WAIT_MS = 2_000

    def close_whenever_shown(self) -> None:
        """Register a handler that closes the popup whenever it blocks an action on this page.

        A click on the X during the popup's opening animation can be lost, so the
        handler clicks again while the popup stays open, up to ``_CLOSE_ATTEMPTS`` times.
        """
        dialog = self._xpath(self._DIALOG)

        def close() -> None:
            for attempt in range(1, self._CLOSE_ATTEMPTS + 1):
                dialog.locator(f"xpath={self._CLOSE_BUTTON}").click()
                try:
                    dialog.wait_for(state="hidden", timeout=self._CLOSE_WAIT_MS)
                except PlaywrightTimeoutError:
                    logger.info("eBay's ship-to popup still open after click %d", attempt)
                    continue
                logger.info("closed eBay's ship-to popup")
                return

        self.page.add_locator_handler(dialog, close)
