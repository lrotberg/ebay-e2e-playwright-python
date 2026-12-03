"""Load data-driven test input from YAML files under ``data/``."""

from pathlib import Path
from typing import Any

import yaml

from ebay.models.scenario import ShoppingScenario

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
"""Folder that holds the test data files."""

SCENARIOS_FILE = DATA_DIR / "shopping_scenarios.yaml"
"""Default file of shopping scenarios."""


class DataFileError(Exception):
    """Raised when a data file is missing, malformed or holds invalid values."""


def load_scenarios(path: Path = SCENARIOS_FILE) -> list[ShoppingScenario]:
    """Read the shopping scenarios from a YAML file.

    The file must have a top-level ``scenarios`` list. Each entry has ``name``,
    ``query``, ``max_price`` and an optional ``limit``.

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
            scenarios.append(ShoppingScenario(**entry))
        except (TypeError, ValueError) as error:
            raise DataFileError(f"{path}: scenario #{index + 1} is invalid: {error}") from error

    names = [scenario.name for scenario in scenarios]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise DataFileError(f"{path}: duplicate scenario names {duplicates}")
    return scenarios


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
