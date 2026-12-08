"""Tests for the calculator endpoints."""

import pytest
from fastapi.testclient import TestClient

CASES = [
    # integers
    ("/add", 5, 3, 8),
    ("/subtract", 5, 3, 2),
    ("/multiply", 5, 3, 15),
    ("/divide", 6, 3, 2),
    # negatives
    ("/add", -5, -3, -8),
    ("/subtract", -5, -3, -2),
    ("/multiply", -5, 3, -15),
    ("/divide", -6, 3, -2),
    # floats
    ("/add", 0.1, 0.2, 0.3),
    ("/subtract", 1.5, 0.25, 1.25),
    ("/multiply", 1.5, 2.5, 3.75),
    ("/divide", 1.0, 4.0, 0.25),
    # zero
    ("/add", 0, 0, 0),
    ("/subtract", 0, 0, 0),
    ("/multiply", 7, 0, 0),
    ("/divide", 0, 5, 0),
]

ENDPOINTS = ["/add", "/subtract", "/multiply", "/divide"]


@pytest.mark.parametrize(("path", "a", "b", "expected"), CASES)
def test_operation(client: TestClient, path: str, a: float, b: float, expected: float) -> None:
    response = client.post(path, json={"a": a, "b": b})
    assert response.status_code == 200
    assert response.json() == {"result": pytest.approx(expected)}


def test_divide_by_zero(client: TestClient) -> None:
    response = client.post("/divide", json={"a": 1, "b": 0})
    assert response.status_code == 400
    assert response.json() == {"detail": "Cannot divide by zero"}


@pytest.mark.parametrize("path", ENDPOINTS)
@pytest.mark.parametrize(
    "body",
    [
        {},
        {"a": 1},
        {"b": 1},
        {"a": "x", "b": 1},
        {"a": 1, "b": "y"},
        {"a": None, "b": 1},
    ],
)
def test_invalid_body_returns_422(client: TestClient, path: str, body: dict) -> None:
    response = client.post(path, json=body)
    assert response.status_code == 422
