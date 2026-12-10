"""Unit tests for core calculator functions."""

import pytest

from core import add, divide, multiply, subtract


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [(1, 2, 3), (-1, 1, 0), (0.5, 0.25, 0.75), (0, 0, 0)],
)
def test_add(a, b, expected):
    assert add(a, b) == expected


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [(5, 3, 2), (3, 5, -2), (0, 0, 0), (1.5, 0.5, 1.0)],
)
def test_subtract(a, b, expected):
    assert subtract(a, b) == expected


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [(2, 3, 6), (-2, 3, -6), (0, 99, 0), (0.5, 4, 2.0)],
)
def test_multiply(a, b, expected):
    assert multiply(a, b) == expected


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [(6, 3, 2), (1, 4, 0.25), (-9, 3, -3), (0, 5, 0)],
)
def test_divide(a, b, expected):
    assert divide(a, b) == expected


def test_divide_by_zero_raises_value_error():
    with pytest.raises(ValueError, match="divide by zero"):
        divide(1, 0)


def test_divide_zero_by_zero_raises_value_error():
    with pytest.raises(ValueError):
        divide(0, 0)
