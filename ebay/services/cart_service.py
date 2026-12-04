"""The cart service: the brief's ``add_items_to_cart`` and ``assert_cart_total_not_exceeds``."""

import logging
import random
from decimal import Decimal

import allure
from playwright.sync_api import Page

from ebay.models.cart_item import CartItem
from ebay.models.price import Price
from ebay.pages.cart_page import CartPage
from ebay.pages.item_page import ItemNotAddableError, ItemPage
from ebay.pages.search_results_page import SearchResultsPage
from ebay.services.budget import assert_within_budget
from ebay.utils.money import to_decimal

logger = logging.getLogger(__name__)


class CartService:
    """Put items into the cart with random variants, then check the cart against a budget.

    Args:
        page: The Playwright page to drive.
        rng: Random source for the variant choices. Pass a seeded one to repeat a run's choices.

    Example:
        >>> cart = CartService(page)
        >>> added = cart.add_items_to_cart(urls)
        >>> cart.assert_cart_total_not_exceeds(220, len(added))
    """

    def __init__(self, page: Page, rng: random.Random | None = None) -> None:
        self.page = page
        self.rng = rng or random.Random()

    @allure.step("Add the items to the cart")
    def add_items_to_cart(self, urls: list[str]) -> list[str]:
        """Open each item, choose random variants, add it to the cart and go back to the search results.

        Each added item gets a log line and a screenshot in the report. An item eBay
        will not sell (no Add to cart button, or a variant with nothing available)
        is skipped with a warning and a screenshot, and the rest go on.

        Args:
            urls: Item page addresses, as the search returns them.

        Returns:
            The URLs that were added, in order.
        """
        results_url = self.page.url
        added: list[str] = []
        for url in urls:
            item = ItemPage(self.page).open(url)
            title = item.title
            try:
                variants = item.choose_random_variants(self.rng)
                item.add_to_cart()
            except ItemNotAddableError as error:
                logger.warning("skipped %s (%s): %s", url, title, error)
                item.attach_screenshot(f"Skipped: {title}")
            else:
                added.append(url)
                logger.info("added %s (%s), variants %s", url, title, variants or "none")
                item.attach_screenshot(f"Added to cart: {title}")
            self._back_to_results(results_url)
        logger.info("added %d of %d items to the cart", len(added), len(urls))
        return added

    def assert_cart_total_not_exceeds(self, budget_per_item: Decimal | int | float, items_count: int) -> None:
        """Open the cart and check its items total against ``budget_per_item × items_count``.

        The items total leaves out shipping, taxes and discounts, because the budget
        is per item (decision 24). Shipping and eBay's Subtotal are logged. The cart
        must hold ``items_count`` items, so the total covers what was added.

        Args:
            budget_per_item: Highest accepted price per item, in the currency eBay displays.
            items_count: Number of items added to the cart.

        Raises:
            ValueError: When ``budget_per_item`` is not a number.
            AssertionError: When the cart holds a different number of items.
            BudgetExceededError: When the items total is above the budget.
        """
        budget_per_item_amount = to_decimal(budget_per_item)
        if budget_per_item_amount is None:
            raise ValueError(f"budget_per_item must be a number, got {budget_per_item!r}")

        with allure.step(f"Check the cart total is at most {budget_per_item_amount} × {items_count}"):
            cart = CartPage(self.page).open()
            cart.attach_summary_screenshot()
            cart.attach_screenshot("Cart (full page)", full_page=True)
            items = cart.items()
            total = cart.items_total()
            budget = budget_per_item_amount * items_count
            report = _cart_check_text(
                items, items_count, total, budget_per_item_amount, budget, cart.shipping_text(), cart.subtotal_text()
            )
            logger.info("cart check:\n%s", report)
            allure.attach(report, name="Cart check", attachment_type=allure.attachment_type.TEXT)

            assert len(items) == items_count, f"the cart holds {len(items)} items, expected {items_count}"
            assert_within_budget(total.high, budget_per_item_amount, items_count)

    def _back_to_results(self, results_url: str) -> None:
        """Return to the search results the flow started from.

        The page is opened by address, not with the browser's Back: choosing a
        variant can add a history entry, so Back may stay on the item.
        """
        with allure.step("Back to the search results"):
            self.page.goto(results_url)
            SearchResultsPage(self.page).wait_until_loaded()


def _cart_check_text(
    items: list[CartItem],
    expected_count: int,
    total: Price,
    budget_per_item: Decimal,
    budget: Decimal,
    shipping: str,
    subtotal: str,
) -> str:
    """Write the cart check as plain text for the report: each item, then the totals and the result."""
    lines = [f"{number}. {item.title}\n   {item.price_shown}" for number, item in enumerate(items, start=1)]
    over = total.high - budget
    result = "within budget" if over <= 0 else f"OVER BUDGET by {total.currency} {over}"
    lines += [
        "",
        f"Items in cart:  {len(items)} (expected {expected_count})",
        f"Items total:    {total}",
        f"Budget:         {total.currency} {budget} ({expected_count} × {budget_per_item})",
        f"Shipping:       {shipping}   (not counted, decision 24)",
        f"Subtotal:       {subtotal}   (not counted)",
        f"Result:         {result}",
    ]
    return "\n".join(lines)
