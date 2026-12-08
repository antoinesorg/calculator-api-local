"""Tests for every server endpoint."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    ("path", "a", "b", "expected"),
    [
        ("/add", 5, 3, 8.0),
        ("/subtract", 5, 3, 2.0),
        ("/multiply", 5, 3, 15.0),
        ("/divide", 6, 3, 2.0),
    ],
)
def test_calculator_endpoints(
    client: TestClient, path: str, a: float, b: float, expected: float
) -> None:
    response = client.post(path, json={"a": a, "b": b})
    assert response.status_code == 200
    assert response.json() == {"result": expected}


def test_divide_by_zero_returns_400(client: TestClient) -> None:
    response = client.post("/divide", json={"a": 1, "b": 0})
    assert response.status_code == 400
    assert response.json() == {"detail": "Cannot divide by zero"}


def test_create_calculation(client: TestClient) -> None:
    response = client.post("/calculations", json={"operation": "mul", "a": 7, "b": 6})
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["operation"] == "mul"
    assert body["result"] == 42.0
    # Observable behavior only: created_at is populated by the default factory.
    assert body["created_at"]
    # Default is timezone-aware UTC (naive datetime.utcnow is rejected by current sqlmodel).
    assert body["created_at"].endswith(("Z", "+00:00"))


def test_create_calculation_unknown_operation(client: TestClient) -> None:
    response = client.post("/calculations", json={"operation": "pow", "a": 2, "b": 3})
    assert response.status_code == 400
    assert "Unknown operation: pow" in response.json()["detail"]


def test_create_calculation_divide_by_zero(client: TestClient) -> None:
    response = client.post("/calculations", json={"operation": "div", "a": 1, "b": 0})
    assert response.status_code == 400
    assert response.json() == {"detail": "Cannot divide by zero"}


def test_list_calculations(client: TestClient) -> None:
    assert client.get("/calculations").json() == []
    client.post("/calculations", json={"operation": "add", "a": 1, "b": 2})
    client.post("/calculations", json={"operation": "sub", "a": 5, "b": 2})
    response = client.get("/calculations")
    assert response.status_code == 200
    # Newest first (order_by created_at desc).
    assert [c["operation"] for c in response.json()] == ["sub", "add"]


def test_get_calculation(client: TestClient) -> None:
    created = client.post("/calculations", json={"operation": "add", "a": 1, "b": 2}).json()
    response = client.get(f"/calculations/{created['id']}")
    assert response.status_code == 200
    assert response.json()["result"] == 3.0


def test_get_calculation_not_found(client: TestClient) -> None:
    response = client.get("/calculations/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Calculation not found"}


def test_delete_calculation(client: TestClient) -> None:
    created = client.post("/calculations", json={"operation": "add", "a": 1, "b": 2}).json()
    response = client.delete(f"/calculations/{created['id']}")
    assert response.status_code == 204
    assert client.get(f"/calculations/{created['id']}").status_code == 404


def test_delete_calculation_not_found(client: TestClient) -> None:
    assert client.delete("/calculations/999").status_code == 404


def test_tests_do_not_create_calculator_db(client: TestClient) -> None:
    client.post("/calculations", json={"operation": "add", "a": 1, "b": 2})
    assert not Path("calculator.db").exists()
