"""The shopping scenario model: one row of data-driven input for the e2e flow."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ShoppingScenario:
    """What to search for, the price cap per item and how many items to collect.

    The cart budget for a scenario is ``max_price`` multiplied by the number of
    items actually added, so ``max_price`` doubles as the per-item budget.

    Attributes:
        name: Short unique identifier, used as the pytest test id.
        query: Text typed into the eBay search box.
        max_price: Highest accepted item price, in the configured currency.
        limit: Most items to collect and add to the cart.

    Raises:
        ValueError: When a field is empty or out of range.

    Example:
        >>> ShoppingScenario(name="shoes", query="shoes", max_price=220, limit=5)
    """

    name: str
    query: str
    max_price: float
    limit: int = 5

    def __post_init__(self) -> None:
        """Validate the fields so bad data fails before the browser starts."""
        if not self.name.strip():
            raise ValueError("name must not be empty")
        if not self.query.strip():
            raise ValueError(f"[{self.name}] query must not be empty")
        if self.max_price <= 0:
            raise ValueError(f"[{self.name}] max_price must be positive, got {self.max_price}")
        if self.limit < 1:
            raise ValueError(f"[{self.name}] limit must be at least 1, got {self.limit}")
