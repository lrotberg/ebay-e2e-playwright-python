"""The search result model: what one result card shows, before any business rule is applied."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchResult:
    """One item card from the search results, as read from the page.

    The price stays as the page's text. The search service parses it and decides
    whether the item fits the price cap.

    Attributes:
        url: The item page address, without eBay's tracking parameters.
        price_text: The price as the card shows it, such as ``ILS 452.18`` or
            ``ILS 313.43 to ILS 369.78``.

    Example:
        >>> SearchResult("https://www.ebay.com/itm/377023692729", "ILS 618.53").url
        'https://www.ebay.com/itm/377023692729'
    """

    url: str
    price_text: str
