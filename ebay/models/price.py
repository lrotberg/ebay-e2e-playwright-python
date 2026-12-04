"""The price model: an amount, or a range of amounts, in one currency."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Price:
    """A price as a search result shows it: one amount, or a range for an item with variants.

    A single amount has ``low == high``. A range such as ``ILS 313.43 to ILS 369.78``
    means the variants (size, colour) cost different amounts. The model does not
    decide how a range compares with a price cap; the search does.

    Attributes:
        low: Lowest amount, a ``Decimal`` in whole cents, not negative.
        high: Highest amount, a ``Decimal`` in whole cents, at least ``low``.
        currency: ISO 4217 code, such as ``ILS`` or ``USD``.

    Raises:
        ValueError: When an amount is negative or ``low`` is above ``high``.

    Example:
        >>> Price(Decimal("313.43"), Decimal("369.78"), "ILS").is_range
        True
    """

    low: Decimal
    high: Decimal
    currency: str

    def __post_init__(self) -> None:
        """Reject a negative amount and a range whose ends are swapped."""
        if self.low < 0:
            raise ValueError(f"price must not be negative, got {self.low}")
        if self.low > self.high:
            raise ValueError(f"price range must go from low to high, got {self.low} to {self.high}")

    @property
    def is_range(self) -> bool:
        """Whether the item's variants cost different amounts."""
        return self.low != self.high

    def __str__(self) -> str:
        """Format the price the way eBay writes it, for logs and reports."""
        if self.is_range:
            return f"{self.currency} {self.low} to {self.currency} {self.high}"
        return f"{self.currency} {self.low}"
