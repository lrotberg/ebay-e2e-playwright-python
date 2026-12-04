"""Cart tests that the scenarios may not reach: an item with variants."""

import random

import allure
import pytest
from playwright.sync_api import Page

from ebay.pages.cart_page import CartPage
from ebay.pages.home_page import HomePage
from ebay.pages.item_page import ItemPage

pytestmark = [pytest.mark.e2e, allure.feature("Cart")]


def test_item_with_variants_is_added_with_random_choices(page: Page) -> None:
    results = HomePage(page).open().search("phone case")  # about 2 in 3 cards have variants; "sneakers" had 0 or 1
    results.show_buy_it_now_only()
    url = next((r.url for r in results.read_results() if " to " in r.price_text), None)
    assert url, "no item with a price range (variants) on the first results page"

    item = ItemPage(page).open(url)
    chosen = item.choose_random_variants(random.Random())
    item.add_to_cart()
    item.attach_screenshot(f"Added with {chosen}")

    assert chosen, "the item has a price range but no variant pickers"
    assert all(chosen.values()), chosen
    assert CartPage(page).open().item_count() == 1
