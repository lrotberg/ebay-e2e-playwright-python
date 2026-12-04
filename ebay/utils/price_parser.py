"""Turn the price text of a search result into a :class:`~ebay.models.price.Price`.

eBay writes a price as a currency followed by an amount: ``ILS 452.18``,
``ILS 1,327.68``, ``$20.00`` or ``US $20.00``. An item with variants shows a
range: ``ILS 313.43 to ILS 369.78``. Which currency appears depends on the country
the tests run from (see decision 18 in ``docs/DECISIONS.md``).
"""

import re
from decimal import Decimal

from ebay.models.price import Price
from ebay.utils.money import CENT

DOLLAR_SIGNS = {"$": "USD", "US $": "USD"}
"""Dollar signs eBay.com uses for US dollars, mapped to their ISO 4217 code."""

_ONE_PRICE = re.compile(
    r"(?P<currency>[A-Z]{3}|(?:US )?\$) ?"
    r"(?P<amount>\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
)
"""A currency (three capital letters, ``$`` or ``US $``), then an amount with optional thousands commas."""

_RANGE_SEPARATOR = re.compile(r" to ")


class PriceParseError(ValueError):
    """Raised when a price text is not in a format eBay uses."""


def parse_price(text: str) -> Price:
    """Parse a price or a price range as eBay displays it.

    Whitespace is normalised first, so non-breaking spaces and line breaks from
    the page do not matter. Both ends of a range must use the same currency.

    Args:
        text: The price text of one search result.

    Returns:
        The price, with amounts as ``Decimal`` in whole cents and the currency as
        an ISO 4217 code. For a single amount ``low`` and ``high`` are equal.

    Raises:
        PriceParseError: When the text is not one price or one range of two
            prices, or a range mixes currencies or goes from high to low.

    Example:
        >>> parse_price("ILS 1,327.68")
        Price(low=Decimal('1327.68'), high=Decimal('1327.68'), currency='ILS')
        >>> str(parse_price("$20.00 to $45.00"))
        'USD 20.00 to USD 45.00'
    """
    normalised = " ".join(text.split())
    parts = _RANGE_SEPARATOR.split(normalised)
    if len(parts) > 2:
        raise PriceParseError(f"expected one price or a range of two, got {text!r}")

    amounts: list[Decimal] = []
    currencies: set[str] = set()
    for part in parts:
        match = _ONE_PRICE.fullmatch(part)
        if match is None:
            raise PriceParseError(f"not a price eBay displays: {text!r}")
        currency = match["currency"]
        currencies.add(DOLLAR_SIGNS.get(currency, currency))
        amounts.append(Decimal(match["amount"].replace(",", "")).quantize(CENT))

    if len(currencies) > 1:
        raise PriceParseError(f"a price range must use one currency, got {text!r}")
    try:
        return Price(low=amounts[0], high=amounts[-1], currency=currencies.pop())
    except ValueError as error:
        raise PriceParseError(f"{error}: {text!r}") from None
