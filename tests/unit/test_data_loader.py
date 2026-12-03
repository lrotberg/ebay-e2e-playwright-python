"""Unit tests for load_scenarios: lenient conversions are applied and logged, bad files are rejected."""

import logging
from decimal import Decimal
from pathlib import Path
from typing import Any

import allure
import pytest

from ebay.models.scenario import ShoppingScenario
from ebay.utils.data_loader import SCENARIOS_FILE, DataFileError, load_scenarios
from ebay.utils.data_loader import logger as loader_logger

pytestmark = [pytest.mark.unit, allure.feature("Data loader")]

LOGGER_NAME = loader_logger.name


def write_yaml(tmp_path: Path, text: str) -> Path:
    """Write ``text`` to a YAML file in ``tmp_path`` and return its path."""
    path = tmp_path / "scenarios.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def one_scenario(tmp_path: Path, fields: str) -> Path:
    """Write a file with one scenario named ``a`` searching ``shoes``, plus ``fields``."""
    return write_yaml(tmp_path, f"scenarios:\n  - {{name: a, query: shoes, {fields}}}\n")


def test_project_data_file_loads() -> None:
    scenarios = load_scenarios(SCENARIOS_FILE)

    assert scenarios
    assert all(isinstance(scenario, ShoppingScenario) for scenario in scenarios)
    assert len({scenario.name for scenario in scenarios}) == len(scenarios)


def test_plain_values_load_without_warnings(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)

    scenario = load_scenarios(one_scenario(tmp_path, "max_price: 29.99, limit: 3"))[0]

    assert scenario.max_price == Decimal("29.99")
    assert scenario.limit == 3
    assert caplog.records == []


@pytest.mark.parametrize(
    ("fields", "attribute", "expected", "warning"),
    [
        pytest.param("max_price: '220'", "max_price", Decimal("220.00"), "given as text", id="price-text-whole"),
        pytest.param("max_price: '29.99'", "max_price", Decimal("29.99"), "given as text", id="price-text-cents"),
        pytest.param("max_price: 10, limit: ' 5 '", "limit", 5, "limit given as text", id="limit-text-padded"),
        pytest.param("max_price: 20.123456789", "max_price", Decimal("20.12"), "rounded down to 20.12", id="price-many-decimals"),
        pytest.param("max_price: 10.000001", "max_price", Decimal("10.00"), "rounded down to 10.00", id="price-tiny-fraction"),
        pytest.param("max_price: 0.111111", "max_price", Decimal("0.11"), "rounded down to 0.11", id="price-near-zero"),
        pytest.param("max_price: 0.9564", "max_price", Decimal("0.95"), "rounded down to 0.95", id="price-under-one"),
        pytest.param("max_price: '20.129'", "max_price", Decimal("20.12"), "rounded down to 20.12", id="price-text-and-rounded"),
    ],
)
def test_lenient_input_is_converted_with_a_warning(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    fields: str,
    attribute: str,
    expected: Any,
    warning: str,
) -> None:
    caplog.set_level(logging.WARNING, logger=LOGGER_NAME)

    scenario = load_scenarios(one_scenario(tmp_path, fields))[0]

    assert getattr(scenario, attribute) == expected
    assert any(warning in record.getMessage() for record in caplog.records)


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        pytest.param("max_price: 'abc'", "must be a number", id="price-not-a-number"),
        pytest.param("max_price: 0.001", "at least 0.01", id="price-rounds-to-zero"),
        pytest.param("max_price: 0", "at least 0.01", id="price-zero"),
        pytest.param("max_price: '-5'", "at least 0.01", id="price-negative-text"),
        pytest.param("max_price: 'inf'", "finite", id="price-infinity-text"),
        pytest.param("max_price: .nan", "finite", id="price-nan"),
        pytest.param("max_price: '1e30'", "too large", id="price-too-large"),
        pytest.param("max_price: 10, limit: '2.5'", "whole number", id="limit-decimal-text"),
        pytest.param("max_price: 10, limit: true", "whole number", id="limit-boolean"),
        pytest.param("max_price: 10, colour: red", "colour", id="unknown-field"),
        pytest.param("limit: 3", "max_price", id="missing-price"),
    ],
)
def test_invalid_scenario_is_rejected(tmp_path: Path, fields: str, message: str) -> None:
    with pytest.raises(DataFileError, match=message):
        load_scenarios(one_scenario(tmp_path, fields))


@pytest.mark.parametrize(
    ("text", "message"),
    [
        pytest.param("scenarios: [", "not valid YAML", id="broken-yaml"),
        pytest.param("- a\n- b\n", "mapping at the top level", id="top-level-list"),
        pytest.param("other: 1\n", "non-empty 'scenarios' list", id="no-scenarios-key"),
        pytest.param("scenarios: []\n", "non-empty 'scenarios' list", id="empty-scenarios"),
        pytest.param("scenarios:\n  - just text\n", "must be a mapping", id="entry-not-mapping"),
        pytest.param(
            "scenarios:\n  - {name: a, query: shoes, max_price: 10}\n  - {name: a, query: hat, max_price: 5}\n",
            "duplicate scenario names",
            id="duplicate-names",
        ),
    ],
)
def test_malformed_file_is_rejected(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(DataFileError, match=message):
        load_scenarios(write_yaml(tmp_path, text))


def test_missing_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(DataFileError, match="not found"):
        load_scenarios(tmp_path / "missing.yaml")
