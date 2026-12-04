"""Money helpers: the rules for turning numbers into exact amounts in whole cents.

Money is held as :class:`~decimal.Decimal`, never as ``float``, because a float
cannot hold every amount exactly (``0.1 + 0.2 != 0.3``) and the cart check
compares money.
"""

from decimal import Decimal

CENT = Decimal("0.01")
"""The smallest price step. Prices are in whole cents, which holds for the currencies eBay shows us (USD, ILS)."""


def to_decimal(value: object) -> Decimal | None:
    """Convert a number to an exact ``Decimal``, or return ``None`` when it is not a number.

    A ``float`` goes through ``str()`` so it keeps the value as written: ``29.99``
    becomes ``Decimal("29.99")``, not the float's binary approximation. Booleans
    and text are not numbers here. Infinity and NaN are converted; callers decide
    whether to accept them.

    Args:
        value: The value to convert.

    Returns:
        The exact ``Decimal``, or ``None`` when ``value`` is not an ``int``,
        ``float`` or ``Decimal``.

    Example:
        >>> to_decimal(29.99)
        Decimal('29.99')
        >>> to_decimal("29.99") is None
        True
    """
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None
    return value if isinstance(value, Decimal) else Decimal(str(value))
