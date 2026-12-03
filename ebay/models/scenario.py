"""The shopping scenario model: one row of data-driven input for the e2e flow."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ShoppingScenario:
    """What to search for, the price cap per item and how many items to collect.

    The cart budget for a scenario is ``max_price`` multiplied by the number of
    items actually added, so ``max_price`` doubles as the per-item budget.

    The two numeric fields follow different rules on purpose:

    - ``max_price`` is a **price**, so it may have cents. Any positive, finite
      number is accepted (``220``, ``29.99``) and stored as a ``float``:
      ``220`` becomes ``220.0``.
    - ``limit`` is a **count of items**, so it must be a whole number of at
      least 1. Decimals (``2.5``) and booleans (``true``) are rejected.

    Attributes:
        name: Short unique identifier, used as the pytest test id. Non-empty text.
        query: Text typed into the eBay search box. Non-empty text.
        max_price: Highest accepted item price, in the configured currency.
            A positive float; whole numbers are stored as floats.
        limit: Most items to collect and add to the cart. A whole number, at least 1.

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
        """Validate types, then ranges, so bad data fails before the browser starts.

        ``max_price`` is stored as a float even when the data gives a whole number.
        """
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError(f"name must be non-empty text, got {self.name!r}")
        if not isinstance(self.query, str) or not self.query.strip():
            raise ValueError(f"[{self.name}] query must be non-empty text, got {self.query!r}")

        if isinstance(self.max_price, bool) or not isinstance(self.max_price, (int, float)):
            raise ValueError(f"[{self.name}] max_price must be a number, got {self.max_price!r}")
        if not math.isfinite(self.max_price) or self.max_price <= 0:
            raise ValueError(f"[{self.name}] max_price must be a positive number, got {self.max_price}")
        object.__setattr__(self, "max_price", float(self.max_price))

        if isinstance(self.limit, bool) or not isinstance(self.limit, int):
            raise ValueError(f"[{self.name}] limit must be a whole number, got {self.limit!r}")
        if self.limit < 1:
            raise ValueError(f"[{self.name}] limit must be at least 1, got {self.limit}")
