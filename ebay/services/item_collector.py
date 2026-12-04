"""The item collector: which search results the search keeps, and why it skips the rest."""

import logging
from decimal import Decimal

from ebay.models.search_result import SearchResult
from ebay.utils.price_parser import PriceParseError, parse_price

logger = logging.getLogger(__name__)


class CurrencyMismatchError(Exception):
    """Raised when result prices come in more than one currency, so they cannot be compared."""


class ItemCollector:
    """Collect result URLs whose price fits a cap, up to a limit, in the order offered.

    The rules (decision 22 in ``docs/DECISIONS.md``):

    - An item is kept when its **highest** price is at or under ``max_price``. For
      a range such as ``ILS 120 to ILS 260`` that is 260, because the cart step
      picks variants at random and any of them must fit the budget.
    - All prices must share one currency. The first price sets it; a different
      one raises :class:`CurrencyMismatchError` instead of comparing across currencies.
    - A card without a link or with a price that cannot be read is skipped with a
      warning, and so is a URL already collected (eBay can repeat an item on a later page).

    Args:
        max_price: Highest accepted price, in the currency eBay displays.
        limit: Most URLs to collect. At least 1.

    Raises:
        ValueError: When ``limit`` is below 1.

    Example:
        >>> collector = ItemCollector(Decimal("220"), limit=5)
        >>> collector.offer(SearchResult("https://www.ebay.com/itm/1", "ILS 99.90"))
        True
        >>> collector.urls
        ['https://www.ebay.com/itm/1']
    """

    def __init__(self, max_price: Decimal, limit: int) -> None:
        if limit < 1:
            raise ValueError(f"limit must be at least 1, got {limit}")
        self.max_price = max_price
        self.limit = limit
        self.urls: list[str] = []
        self.currency: str | None = None
        """The currency of the prices seen so far; ``None`` until the first price is read."""

    @property
    def is_full(self) -> bool:
        """Whether ``limit`` URLs have been collected."""
        return len(self.urls) >= self.limit

    def offer(self, result: SearchResult) -> bool:
        """Keep ``result`` if it passes the rules and the collector is not full.

        Args:
            result: One result card as read from the page.

        Returns:
            ``True`` when the URL was kept, ``False`` when it was skipped.

        Raises:
            CurrencyMismatchError: When the price's currency differs from earlier prices.
        """
        if self.is_full:
            return False
        if not result.url:
            logger.warning("skipped a card without an item link (price %r)", result.price_text)
            return False
        if result.url in self.urls:
            logger.debug("skipped %s: already collected", result.url)
            return False
        try:
            price = parse_price(result.price_text)
        except PriceParseError as error:
            logger.warning("skipped %s: %s", result.url, error)
            return False

        self._check_currency(price.currency, result.url)
        if price.high > self.max_price:
            logger.info("skipped %s: %s is above %s %s", result.url, price, price.currency, self.max_price)
            return False
        self.urls.append(result.url)
        logger.info("kept %s: %s (%d of %d)", result.url, price, len(self.urls), self.limit)
        return True

    def _check_currency(self, currency: str, url: str) -> None:
        """Remember the first currency seen and reject any other."""
        if self.currency is None:
            self.currency = currency
            logger.info("prices are in %s", currency)
        elif currency != self.currency:
            raise CurrencyMismatchError(
                f"{url} is priced in {currency}, earlier results in {self.currency}; "
                "prices in different currencies cannot be compared"
            )
