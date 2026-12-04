"""The item page: variant pickers and the Add to cart button."""

import logging
import random

import allure
from playwright.sync_api import expect

from ebay.pages.base_page import BasePage

logger = logging.getLogger(__name__)


class ItemNotAddableError(Exception):
    """Raised when an item cannot go into the cart: no Add to cart button, or a variant with no choice left."""


class ItemPage(BasePage):
    """One eBay item page.

    The locators are explained in decision 25 in ``docs/DECISIONS.md``.

    Example:
        >>> item = ItemPage(page).open("https://www.ebay.com/itm/177357870263")
        >>> item.choose_random_variants(random.Random())
        {'Color': 'Yellow', 'Size': 'EUR43=UK8.5=US9.5'}
        >>> item.add_to_cart()
    """

    _TITLE = "(//h1)[1]"

    _VARIANT_PICKER = "//div[@data-testid='x-msku-evo']//button[@aria-haspopup='listbox']"
    """One button per variant (Color, Size...), inside eBay's multi-SKU block."""

    _OPTION_LIST = "//div[@id='{list_id}'][@role='listbox']"
    """The picker's list of options, named by the picker's ``aria-controls``."""

    _AVAILABLE_OPTION = "./div[@role='option'][@data-sku-value-name][not(@aria-disabled='true')][not(contains(., 'Out of stock'))]"
    """A value that can be chosen; the "Select" placeholder has no value name."""

    _ADD_TO_CART = "//a[contains(@href,'cart.payments.ebay.com/sc/add')]"
    """The link's address is eBay's add-to-cart endpoint, so it names what the button does."""

    _ADDED_DIALOG_CART_LINK = "//div[@role='dialog']//a[contains(@href,'cart.ebay.com')]"
    """"See in cart" in the dialog that opens after Add to cart. It appears only once the add is done."""

    @allure.step("Open item {url}")
    def open(self, url: str) -> "ItemPage":
        """Go to an item page.

        Args:
            url: The item page address.

        Returns:
            This page, so calls can be chained.
        """
        self.page.goto(url)
        return self

    @property
    def title(self) -> str:
        """The item's title, for logs and report names."""
        return self._xpath(self._TITLE).inner_text().strip()

    @allure.step("Choose a random value for every variant")
    def choose_random_variants(self, rng: random.Random) -> dict[str, str]:
        """Pick a random available value in every variant picker, in page order.

        Pickers are filled one by one because a choice can change what the next
        picker offers (a colour may not come in every size).

        Args:
            rng: The random source, so a test can make the choice repeatable.

        Returns:
            Each picker's label mapped to the chosen value. Empty when the item has no variants.

        Raises:
            ItemNotAddableError: When a picker has no available value.
        """
        chosen: dict[str, str] = {}
        pickers = self._xpath(self._VARIANT_PICKER)
        for index in range(pickers.count()):
            picker = pickers.nth(index)
            label = picker.inner_text().split(":")[0].strip()
            picker.click()
            option_list = self._xpath(self._OPTION_LIST.format(list_id=picker.get_attribute("aria-controls")))
            expect(option_list).to_be_visible()
            values = option_list.locator(f"xpath={self._AVAILABLE_OPTION}").all()
            if not values:
                raise ItemNotAddableError(f"no available value for {label!r}")
            option = rng.choice(values)
            value = option.get_attribute("data-sku-value-name") or ""
            option.click()
            expect(picker).to_contain_text(value)
            chosen[label] = value
        return chosen

    @allure.step("Add to cart")
    def add_to_cart(self) -> None:
        """Click Add to cart and wait until eBay confirms the item is in the cart.

        Raises:
            ItemNotAddableError: When the page has no Add to cart button.
        """
        button = self._xpath(self._ADD_TO_CART)
        if button.count() == 0:
            raise ItemNotAddableError("the page has no Add to cart button")
        button.first.click()
        expect(self._xpath(self._ADDED_DIALOG_CART_LINK).first).to_be_visible()
