"""Tests for the calculator endpoints."""

import pytest


@pytest.mark.parametrize(
    ("path", "a", "b", "expected"),
    [
        ("/add", 2, 3, 5),
        ("/subtract", 5, 3, 2),
        ("/multiply", 4, 3, 12),
        ("/divide", 10, 4, 2.5),
    ],
)
def test_happy_paths(client, path, a, b, expected):
    response = client.post(path, json={"a": a, "b": b})
    assert response.status_code == 200
    assert response.json() == {"result": expected}


def test_divide_by_zero_returns_400(client):
    response = client.post("/divide", json={"a": 1, "b": 0})
    assert response.status_code == 400
    assert response.json()["detail"] == "Cannot divide by zero"


@pytest.mark.parametrize("path", ["/add", "/subtract", "/multiply", "/divide"])
def test_invalid_body_returns_422(client, path):
    assert client.post(path, json={"a": "x", "b": 1}).status_code == 422
    assert client.post(path, json={"a": 1}).status_code == 422


def test_unknown_operation_returns_400(client):
    response = client.post("/calculations", json={"operation": "pow", "a": 2, "b": 3})
    assert response.status_code == 400
    assert "Unknown operation: pow" in response.json()["detail"]
