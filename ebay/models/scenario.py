"""The shopping scenario model: one row of data-driven input for the e2e flow."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

CENT = Decimal("0.01")
"""The smallest price step. Prices are in whole cents, which holds for the pinned currency (USD)."""


@dataclass(frozen=True)
class ShoppingScenario:
    """What to search for, the price cap per item and how many items to collect.

    The cart budget for a scenario is ``max_price`` multiplied by the number of
    items actually added, so ``max_price`` doubles as the per-item budget.

    The two numeric fields follow different rules on purpose:

    - ``max_price`` is a **price in whole cents**. It is stored as a ``Decimal``,
      because a float cannot hold every amount exactly (``0.1 + 0.2 != 0.3``) and
      the cart check compares money. Any number with at most 2 decimal places and
      a value of at least ``0.01`` is accepted (``220``, ``29.99``), and is stored
      with exactly 2 places: ``220`` becomes ``Decimal("220.00")``.
    - ``limit`` is a **count of items**, so it must be a whole number of at
      least 1. Decimals (``2.5``) and booleans (``true``) are rejected.

    This model is strict. Lenient input, such as numbers written as text or prices
    with more than 2 decimal places, is converted by the data loader before the
    model sees it.

    Attributes:
        name: Short unique identifier, used as the pytest test id. Non-empty text.
        query: Text typed into the eBay search box. Non-empty text.
        max_price: Highest accepted item price, in the configured currency.
            A ``Decimal`` with 2 decimal places, at least ``0.01``.
        limit: Most items to collect and add to the cart. A whole number, at least 1.

    Raises:
        ValueError: When a field has the wrong type or is out of range.

    Example:
        >>> ShoppingScenario(name="shoes", query="shoes", max_price=220, limit=5).max_price
        Decimal('220.00')
    """

    name: str
    query: str
    max_price: Decimal
    limit: int = 5

    def __post_init__(self) -> None:
        """Validate types, then ranges, so bad data fails before the browser starts.

        ``max_price`` may be given as an ``int``, ``float`` or ``Decimal`` and is
        stored as a ``Decimal`` with 2 decimal places.
        """
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError(f"name must be non-empty text, got {self.name!r}")
        if not isinstance(self.query, str) or not self.query.strip():
            raise ValueError(f"[{self.name}] query must be non-empty text, got {self.query!r}")

        object.__setattr__(self, "max_price", self._validated_price(self.max_price))

        if isinstance(self.limit, bool) or not isinstance(self.limit, int):
            raise ValueError(f"[{self.name}] limit must be a whole number, got {self.limit!r}")
        if self.limit < 1:
            raise ValueError(f"[{self.name}] limit must be at least 1, got {self.limit}")

    def _validated_price(self, value: object) -> Decimal:
        """Convert ``value`` to an exact ``Decimal`` and check it is a price in whole cents."""
        if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
            raise ValueError(f"[{self.name}] max_price must be a number, got {value!r}")

        # str() keeps the value as written: Decimal(29.99) would carry float noise.
        price = value if isinstance(value, Decimal) else Decimal(str(value))
        if not price.is_finite():
            raise ValueError(f"[{self.name}] max_price must be a finite number, got {value!r}")
        if price.as_tuple().exponent < -2:
            raise ValueError(f"[{self.name}] max_price must have at most 2 decimal places, got {value!r}")
        if price < CENT:
            raise ValueError(f"[{self.name}] max_price must be at least {CENT}, got {value!r}")
        try:
            return price.quantize(CENT)
        except InvalidOperation:
            raise ValueError(f"[{self.name}] max_price is too large, got {value!r}") from None
