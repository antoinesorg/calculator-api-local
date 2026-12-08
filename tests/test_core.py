"""Tests for core calculator functions."""

import pytest

from core import add, divide, multiply, subtract


def test_add() -> None:
    assert add(2, 3) == 5
    assert add(-1, 1) == 0
    assert add(0.5, 0.25) == 0.75


def test_subtract() -> None:
    assert subtract(5, 3) == 2
    assert subtract(3, 5) == -2


def test_multiply() -> None:
    assert multiply(4, 3) == 12
    assert multiply(-2, 3) == -6
    assert multiply(5, 0) == 0


def test_divide() -> None:
    assert divide(6, 3) == 2
    assert divide(1, 4) == 0.25
    assert divide(0, 5) == 0


def test_divide_by_zero_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Cannot divide by zero"):
        divide(1, 0)
