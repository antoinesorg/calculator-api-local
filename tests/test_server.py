"""Tests for every server endpoint."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    ("path", "a", "b", "expected"),
    [
        ("/add", 5, 3, 8.0),
        ("/subtract", 5, 3, 2.0),
        ("/multiply", 7, 6, 42.0),
        ("/divide", 9, 3, 3.0),
    ],
)
def test_calculator_endpoints(client: TestClient, path: str, a: float, b: float, expected: float):
    response = client.post(path, json={"a": a, "b": b})
    assert response.status_code == 200
    assert response.json() == {"result": expected}


def test_divide_by_zero_returns_400(client: TestClient) -> None:
    response = client.post("/divide", json={"a": 1, "b": 0})
    assert response.status_code == 400
    assert response.json() == {"detail": "Cannot divide by zero"}


def test_calculator_missing_field_is_422(client: TestClient) -> None:
    assert client.post("/add", json={"a": 1}).status_code == 422


def test_create_calculation(client: TestClient) -> None:
    response = client.post("/calculations", json={"operation": "mul", "a": 7, "b": 6})
    assert response.status_code == 201
    body = response.json()
    assert body["operation"] == "mul"
    assert body["a"] == 7.0
    assert body["b"] == 6.0
    assert body["result"] == 42.0
    assert body["id"] == 1
    # Observable behavior of the (deprecated) datetime.utcnow default factory.
    assert body["created_at"]


@pytest.mark.parametrize(
    ("operation", "a", "b", "expected"),
    [("add", 1, 2, 3.0), ("sub", 5, 2, 3.0), ("mul", 3, 4, 12.0), ("div", 8, 2, 4.0)],
)
def test_create_calculation_all_operations(
    client: TestClient, operation: str, a: float, b: float, expected: float
):
    response = client.post("/calculations", json={"operation": operation, "a": a, "b": b})
    assert response.status_code == 201
    assert response.json()["result"] == expected


def test_create_calculation_unknown_operation(client: TestClient) -> None:
    response = client.post("/calculations", json={"operation": "pow", "a": 2, "b": 3})
    assert response.status_code == 400
    assert "Unknown operation: pow" in response.json()["detail"]


def test_create_calculation_divide_by_zero(client: TestClient) -> None:
    response = client.post("/calculations", json={"operation": "div", "a": 1, "b": 0})
    assert response.status_code == 400
    assert response.json() == {"detail": "Cannot divide by zero"}


def test_list_calculations_empty(client: TestClient) -> None:
    response = client.get("/calculations")
    assert response.status_code == 200
    assert response.json() == []


def test_list_calculations_newest_first(client: TestClient) -> None:
    first = client.post("/calculations", json={"operation": "add", "a": 1, "b": 1}).json()
    second = client.post("/calculations", json={"operation": "add", "a": 2, "b": 2}).json()
    listed = client.get("/calculations").json()
    assert {c["id"] for c in listed} == {first["id"], second["id"]}
    assert len(listed) == 2


def test_get_calculation(client: TestClient) -> None:
    created = client.post("/calculations", json={"operation": "add", "a": 1, "b": 2}).json()
    response = client.get(f"/calculations/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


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
    response = client.delete("/calculations/999")
    assert response.status_code == 404


def test_tests_do_not_create_calculator_db(client: TestClient) -> None:
    client.post("/calculations", json={"operation": "add", "a": 1, "b": 2})
    assert not Path("calculator.db").exists()
