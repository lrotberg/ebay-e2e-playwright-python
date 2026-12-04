"""Authentication: an interface for signing in, and the guest stub the flow uses."""

import logging
from abc import ABC, abstractmethod

import allure
from playwright.sync_api import Page

logger = logging.getLogger(__name__)


class Authenticator(ABC):
    """How a test run gets its eBay session.

    The flow depends on this interface only, so a real sign-in can replace the
    guest stub without changing the services or the tests.
    """

    @abstractmethod
    def sign_in(self, page: Page) -> None:
        """Prepare ``page`` with the session the run should use.

        Args:
            page: The Playwright page the flow will drive.
        """


class GuestAuthenticator(Authenticator):
    """Stay a guest: eBay lets guests search and fill a cart, so no sign-in is needed.

    A real sign-in would need credentials and would face eBay's bot checks, both
    outside the brief, which asks for a stub.

    Example:
        >>> GuestAuthenticator().sign_in(page)
    """

    @allure.step("Continue as a guest")
    def sign_in(self, page: Page) -> None:
        """Do nothing but log that the run is a guest session.

        Args:
            page: The Playwright page the flow will drive. Not changed.
        """
        logger.info("continuing as a guest, no sign-in")
