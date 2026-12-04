"""The cart budget rule, kept apart from the browser so it can be unit tested."""

from decimal import Decimal


class BudgetExceededError(AssertionError):
    """Raised when the cart's items total is above the budget. An ``AssertionError``, so pytest reports a failure."""


def assert_within_budget(items_total: Decimal, budget_per_item: Decimal, items_count: int) -> Decimal:
    """Check that ``items_total`` is at or under ``budget_per_item × items_count``.

    Args:
        items_total: The cart's item prices added up, without shipping or taxes.
        budget_per_item: Highest accepted price per item, in the same currency.
        items_count: Number of items the budget covers. Zero gives a budget of zero.

    Returns:
        The budget, for logs and reports.

    Raises:
        ValueError: When ``items_count`` is negative.
        BudgetExceededError: When the total is above the budget.

    Example:
        >>> assert_within_budget(Decimal("400.00"), Decimal("220"), 2)
        Decimal('440')
    """
    if items_count < 0:
        raise ValueError(f"items_count must not be negative, got {items_count}")
    budget = budget_per_item * items_count
    if items_total > budget:
        raise BudgetExceededError(
            f"cart items total {items_total} is above the budget {budget} ({items_count} × {budget_per_item})"
        )
    return budget
