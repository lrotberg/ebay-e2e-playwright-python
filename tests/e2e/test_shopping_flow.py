"""The full flow for each scenario in the data file: search, add to cart, check the cart total."""

import allure
import pytest
from playwright.sync_api import Page

from config.settings import Settings
from ebay.models.scenario import ShoppingScenario
from ebay.services.auth_service import Authenticator, GuestAuthenticator
from ebay.services.cart_service import CartService
from ebay.services.search_service import SearchService
from ebay.utils.data_loader import load_scenarios

pytestmark = [pytest.mark.e2e, allure.feature("Shopping flow")]


@pytest.fixture
def authenticator() -> Authenticator:
    """Return the guest stub: the brief asks for no real sign-in."""
    return GuestAuthenticator()


@pytest.mark.parametrize("scenario", load_scenarios(), ids=lambda s: s.name)
def test_cart_total_stays_within_budget(
    page: Page, settings: Settings, authenticator: Authenticator, scenario: ShoppingScenario
) -> None:
    authenticator.sign_in(page)
    urls = SearchService(page, settings.max_pages).search_items_by_name_under_price(
        scenario.query, scenario.max_price, scenario.limit
    )
    assert urls, f"the search for {scenario.query!r} found no items under {scenario.max_price}"

    cart = CartService(page)
    added = cart.add_items_to_cart(urls)
    assert added, "no item could be added to the cart"

    cart.assert_cart_total_not_exceeds(scenario.max_price, len(added))
