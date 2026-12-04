"""Unit tests for assert_within_budget: totals at, under and over budget_per_item × items_count."""

from decimal import Decimal

import allure
import pytest

from ebay.services.budget import BudgetExceededError, assert_within_budget

pytestmark = [pytest.mark.unit, allure.feature("Cart budget")]


@pytest.mark.parametrize(
    ("total", "per_item", "count", "budget"),
    [
        pytest.param("439.99", "220.00", 2, "440.00", id="under"),
        pytest.param("440.00", "220.00", 2, "440.00", id="equal-is-allowed"),
        pytest.param("0.00", "220.00", 0, "0.00", id="no-items-no-budget"),
    ],
)
def test_total_within_budget_passes(total: str, per_item: str, count: int, budget: str) -> None:
    assert assert_within_budget(Decimal(total), Decimal(per_item), count) == Decimal(budget)


@pytest.mark.parametrize(
    ("total", "per_item", "count"),
    [
        pytest.param("440.01", "220.00", 2, id="one-cent-over"),
        pytest.param("0.01", "220.00", 0, id="anything-over-zero-items"),
    ],
)
def test_total_over_budget_fails(total: str, per_item: str, count: int) -> None:
    with pytest.raises(BudgetExceededError, match=f"cart items total {total} is above the budget"):
        assert_within_budget(Decimal(total), Decimal(per_item), count)


def test_budget_error_is_reported_as_a_test_failure() -> None:
    assert issubclass(BudgetExceededError, AssertionError)


def test_negative_item_count_is_rejected() -> None:
    with pytest.raises(ValueError, match="must not be negative"):
        assert_within_budget(Decimal("0"), Decimal("220"), -1)
