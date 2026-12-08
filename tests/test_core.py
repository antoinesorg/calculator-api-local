"""Tests for core calculator functions."""

import pytest

from core import add, divide, multiply, subtract


def test_add() -> None:
    assert add(2, 3) == 5
    assert add(-2, -3) == -5
    assert add(0.5, 0.25) == 0.75


def test_subtract() -> None:
    assert subtract(5, 3) == 2
    assert subtract(3, 5) == -2
    assert subtract(-1, -1) == 0
    assert subtract(1.5, 0.5) == 1.0


def test_multiply() -> None:
    assert multiply(4, 3) == 12
    assert multiply(-4, 3) == -12
    assert multiply(-4, -3) == 12
    assert multiply(0.5, 4) == 2.0
    assert multiply(7, 0) == 0


def test_divide() -> None:
    assert divide(6, 3) == 2
    assert divide(-6, 3) == -2
    assert divide(-6, -3) == 2
    assert divide(1, 4) == 0.25
    assert divide(0, 5) == 0


@pytest.mark.parametrize("a", [1, -1, 0, 2.5])
@pytest.mark.parametrize("b", [0, 0.0, -0.0])
def test_divide_by_zero_raises(a: float, b: float) -> None:
    with pytest.raises(ValueError, match="Cannot divide by zero"):
        divide(a, b)
