"""Unit tests for to_decimal: numbers become exact Decimals, anything else becomes None."""

from decimal import Decimal

import allure
import pytest

from ebay.utils.money import CENT, to_decimal

pytestmark = [pytest.mark.unit, allure.feature("Money")]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(220, Decimal("220"), id="int"),
        pytest.param(29.99, Decimal("29.99"), id="float-kept-as-written"),
        pytest.param(0.1, Decimal("0.1"), id="float-without-binary-noise"),
        pytest.param(Decimal("5.50"), Decimal("5.50"), id="decimal-unchanged"),
    ],
)
def test_number_becomes_exact_decimal(value: object, expected: Decimal) -> None:
    result = to_decimal(value)

    assert isinstance(result, Decimal)
    assert result == expected
    assert str(result) == str(expected)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(True, id="boolean"),
        pytest.param("29.99", id="text"),
        pytest.param(None, id="none"),
        pytest.param([1], id="list"),
    ],
)
def test_non_number_becomes_none(value: object) -> None:
    assert to_decimal(value) is None


def test_infinity_is_converted_for_the_caller_to_judge() -> None:
    result = to_decimal(float("inf"))

    assert result is not None
    assert not result.is_finite()


def test_cent_is_one_hundredth() -> None:
    assert CENT == Decimal("0.01")
    assert CENT.as_tuple().exponent == -2
