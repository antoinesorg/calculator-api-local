import pytest

from core import add, subtract, multiply, divide


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (1, 2, 3),
        (-1, -2, -3),
        (0, 0, 0),
        (-5, 5, 0),
    ],
)
def test_add(a: float, b: float, expected: float) -> None:
    assert add(a, b) == expected


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (5, 2, 3),
        (-5, -2, -3),
        (0, 0, 0),
        (-5, 5, -10),
    ],
)
def test_subtract(a: float, b: float, expected: float) -> None:
    assert subtract(a, b) == expected


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (2, 3, 6),
        (-2, 3, -6),
        (2, -3, -6),
        (0, 10, 0),
    ],
)
def test_multiply(a: float, b: float, expected: float) -> None:
    assert multiply(a, b) == expected


@pytest.mark.parametrize(
    "a, b, expected",
    [
        (6, 3, 2),
        (-8, 2, -4),
        (0, 5, 0),
    ],
)
def test_divide(a: float, b: float, expected: float) -> None:
    assert divide(a, b) == expected


def test_divide_by_zero_raises_value_error() -> None:
    with pytest.raises(ValueError) as exc_info:
        divide(1, 0)

    assert str(exc_info.value) == "Cannot divide by zero"

