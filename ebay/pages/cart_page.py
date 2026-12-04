"""The cart page: the items in the cart and the order summary."""

import re

import allure
from playwright.sync_api import expect

from ebay.models.cart_item import CartItem
from ebay.models.price import Price
from ebay.pages.base_page import BasePage
from ebay.utils.price_parser import PriceParseError, parse_price

_IN_BRACKETS = re.compile(r"\((.+)\)")


class CartPage(BasePage):
    """The eBay cart. Its summary rows carry ``data-test-id`` attributes named after what they show.

    Example:
        >>> cart = CartPage(page).open()
        >>> cart.items_total()
        Price(low=Decimal('88.81'), high=Decimal('88.81'), currency='ILS')
    """

    URL = "https://cart.ebay.com/"
    """The cart lives on its own host, so it is not relative to the base URL."""

    _CART_ITEM_ROW = "//*[@data-test-id='list-summary']"
    _ITEM_TITLE = ".//*[@data-test-id='cart-item-link']"
    _SUMMARY = "//*[@data-test-id='cart-summary']"
    _ITEMS_TOTAL = "//*[@data-test-id='ITEM_TOTAL']"
    """The "Item (n)" row: item prices only, before shipping, taxes and discounts (decision 24)."""

    _SHIPPING = "//*[@data-test-id='SHIPPING']"
    _SUBTOTAL = "//*[@data-test-id='SUBTOTAL']"

    @allure.step("Open the cart")
    def open(self) -> "CartPage":
        """Go to the cart and wait for its order summary.

        Returns:
            This page, so calls can be chained.
        """
        self.page.goto(self.URL)
        expect(self._xpath(self._ITEMS_TOTAL)).to_be_visible()
        return self

    def item_count(self) -> int:
        """The number of items listed in the cart."""
        return self._xpath(self._CART_ITEM_ROW).count()

    def items(self) -> list[CartItem]:
        """Each item's full title and price, in cart order.

        Raises:
            PriceParseError: When an item row shows no price the parser can read.
        """
        items = []
        for row in self._xpath(self._CART_ITEM_ROW).all():
            title = row.locator(f"xpath={self._ITEM_TITLE}").inner_text().strip()
            shown, price = _read_item_price(row.inner_text().splitlines())
            items.append(CartItem(title, shown, price))
        return items

    def attach_summary_screenshot(self) -> None:
        """Attach a screenshot of the order summary box alone, small enough to read in the report."""
        allure.attach(
            self._xpath(self._SUMMARY).screenshot(), name="Cart summary", attachment_type=allure.attachment_type.PNG
        )

    def items_total(self) -> Price:
        """The sum of the item prices, without shipping, taxes or discounts.

        Raises:
            PriceParseError: When the row does not hold a price.
        """
        return parse_price(self._xpath(self._ITEMS_TOTAL).inner_text())

    def shipping_text(self) -> str:
        """The shipping row as shown (a price or "Free"), for logs only."""
        return self._row_text(self._SHIPPING)

    def subtotal_text(self) -> str:
        """eBay's Subtotal row as shown (items plus shipping, minus discounts), for logs only."""
        return self._row_text(self._SUBTOTAL)

    def _row_text(self, xpath: str) -> str:
        """Text of a summary row, or ``"(not shown)"`` when eBay leaves the row out."""
        row = self._xpath(xpath)
        return row.inner_text().strip() if row.count() else "(not shown)"


def _read_item_price(lines: list[str]) -> tuple[str, Price]:
    """Find an item's price in the lines of its cart row.

    The row has no attribute on the price, so the lines are read in order: the
    first price is the item's, and a next line in brackets, such as
    ``(ILS 55.63)``, is the same price in the cart's currency. Reading stops at the
    shipping line (``+ US $3.99``). A listed price the parser does not know, such
    as ``C $45.00``, is shown as is and the amount in brackets is used.
    """
    lines = [line.strip() for line in lines if line.strip()]
    for index, line in enumerate(lines):
        if line.startswith("+"):
            break
        bracketed = _IN_BRACKETS.fullmatch(line)
        if bracketed and index > 0:
            return f"{lines[index - 1]} {line}", parse_price(bracketed.group(1))
        try:
            price = parse_price(line)
        except PriceParseError:
            continue
        following = lines[index + 1] if index + 1 < len(lines) else ""
        if not _IN_BRACKETS.fullmatch(following):
            return line, price
    raise PriceParseError(f"no item price in the cart row: {lines}")
