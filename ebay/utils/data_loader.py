"""Load data-driven test input from YAML files under ``data/``."""

import logging
from decimal import ROUND_DOWN, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import yaml

from ebay.models.scenario import CENT, ShoppingScenario

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
"""Folder that holds the test data files."""

SCENARIOS_FILE = DATA_DIR / "shopping_scenarios.yaml"
"""Default file of shopping scenarios."""

_NUMERIC_FIELDS: dict[str, type] = {"max_price": Decimal, "limit": int}
"""Scenario fields that may arrive as text and their target types."""


class DataFileError(Exception):
    """Raised when a data file is missing, malformed or holds invalid values."""


def load_scenarios(path: Path = SCENARIOS_FILE) -> list[ShoppingScenario]:
    """Read the shopping scenarios from a YAML file.

    The file must have a top-level ``scenarios`` list. Each entry has ``name``,
    ``query``, ``max_price`` and an optional ``limit``.

    Before validation, two lenient conversions are applied, each logged as a warning:

    - Numbers written as text are converted: ``max_price: '29.99'`` becomes
      ``Decimal("29.99")`` and ``limit: '5'`` becomes ``5``. Text that is not a
      valid number for its field, such as ``'abc'`` or ``limit: '2.5'``, is passed
      on unchanged and rejected by :class:`ShoppingScenario`.
    - A ``max_price`` with more than 2 decimal places is rounded **down** to whole
      cents: ``20.123456789`` becomes ``20.12``. Rounding down changes nothing in
      practice: a price in whole cents is at or under ``20.123…`` exactly when it
      is at or under ``20.12``. A value that rounds down below ``0.01``, such as
      ``0.001``, is then rejected by the model.

    Args:
        path: YAML file to read.

    Returns:
        The scenarios in file order.

    Raises:
        DataFileError: When the file is missing, the structure is wrong, an entry
            has unknown or missing fields, or two scenarios share a name.

    Example:
        >>> [s.name for s in load_scenarios()]
        ['shoes-under-220', 'wireless-mouse-under-30']
    """
    entries = _read_yaml(path).get("scenarios")
    if not isinstance(entries, list) or not entries:
        raise DataFileError(f"{path} must have a non-empty 'scenarios' list")

    scenarios: list[ShoppingScenario] = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise DataFileError(f"{path}: scenario #{index + 1} must be a mapping")
        try:
            prepared = _round_price_to_cents(_convert_numeric_text(entry, index), index)
            scenarios.append(ShoppingScenario(**prepared))
        except (TypeError, ValueError) as error:
            raise DataFileError(f"{path}: scenario #{index + 1} is invalid: {error}") from error

    names = [scenario.name for scenario in scenarios]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise DataFileError(f"{path}: duplicate scenario names {duplicates}")
    return scenarios


def _convert_numeric_text(entry: dict[str, Any], index: int) -> dict[str, Any]:
    """Return a copy of ``entry`` with numeric fields given as text converted to numbers.

    Values that do not convert are left unchanged, so the model reports them.
    """
    converted = dict(entry)
    label = entry.get("name", f"#{index + 1}")
    for field, target in _NUMERIC_FIELDS.items():
        value = converted.get(field)
        if not isinstance(value, str):
            continue
        try:
            number = target(value.strip())
        except (ValueError, InvalidOperation):
            continue
        logger.warning(
            "scenario %r: %s given as text %r, converted to %s", label, field, value, number
        )
        converted[field] = number
    return converted


def _round_price_to_cents(entry: dict[str, Any], index: int) -> dict[str, Any]:
    """Return a copy of ``entry`` with a finite ``max_price`` rounded down to whole cents.

    Values that are not numbers, not finite, or too large to round are left
    unchanged, so the model reports them.
    """
    value = entry.get("max_price")
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return entry
    price = value if isinstance(value, Decimal) else Decimal(str(value))
    if not price.is_finite() or price.as_tuple().exponent >= -2:
        return entry

    try:
        rounded = price.quantize(CENT, rounding=ROUND_DOWN)
    except InvalidOperation:
        return entry
    label = entry.get("name", f"#{index + 1}")
    logger.warning(
        "scenario %r: max_price %s has more than 2 decimal places, rounded down to %s",
        label, value, rounded,
    )
    return {**entry, "max_price": rounded}


def _read_yaml(path: Path) -> dict[str, Any]:
    """Parse a YAML file that must contain a mapping at the top level."""
    if not path.is_file():
        raise DataFileError(f"Data file not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise DataFileError(f"{path} is not valid YAML: {error}") from error
    if not isinstance(data, dict):
        raise DataFileError(f"{path} must contain a mapping at the top level")
    return data
