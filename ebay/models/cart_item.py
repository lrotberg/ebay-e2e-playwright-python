"""The cart item model: one line of the cart, as the report lists it."""

from dataclasses import dataclass

from ebay.models.price import Price


@dataclass(frozen=True)
class CartItem:
    """One item in the cart.

    Attributes:
        title: The item's full title.
        price_shown: The price as the cart shows it, such as ``US $17.09 (ILS 55.63)``
            for an item listed in another currency, or ``ILS 89.52``.
        price: The price in the cart's currency (the amount in brackets, when there is one).

    Example:
        >>> CartItem("Wireless mouse", "US $17.09 (ILS 55.63)", Price(Decimal("55.63"), Decimal("55.63"), "ILS")).price.low
        Decimal('55.63')
    """

    title: str
    price_shown: str
    price: Price
