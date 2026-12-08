"""Tests for server endpoints (in-memory DB via conftest fixtures)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

import server


@pytest.mark.parametrize(
    ("path", "a", "b", "expected"),
    [
        ("add", 2, 3, 5),
        ("add", -2.5, 1, -1.5),
        ("subtract", 5, 8, -3),
        ("multiply", 4, -2.5, -10),
        ("divide", 9, 3, 3),
        ("divide", -1, 4, -0.25),
    ],
)
def test_calculator_posts(client: TestClient, path: str, a: float, b: float, expected: float):
    resp = client.post(f"/{path}", json={"a": a, "b": b})
    assert resp.status_code == 200
    assert resp.json() == {"result": expected}


def test_divide_by_zero_400(client: TestClient) -> None:
    resp = client.post("/divide", json={"a": 1, "b": 0})
    assert resp.status_code == 400
    assert resp.json() == {"detail": "Cannot divide by zero"}


@pytest.mark.parametrize("path", ["add", "subtract", "multiply", "divide"])
def test_missing_fields_422(client: TestClient, path: str) -> None:
    assert client.post(f"/{path}", json={"a": 1}).status_code == 422


def test_create_calculation(client: TestClient) -> None:
    resp = client.post("/calculations", json={"operation": "add", "a": 1, "b": 2})
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] == 1
    assert (body["operation"], body["a"], body["b"], body["result"]) == ("add", 1, 2, 3)
    # Observable behavior only: created_at is present and non-empty.
    assert body["created_at"]


def test_create_persists_in_session(client: TestClient, session: Session) -> None:
    client.post("/calculations", json={"operation": "mul", "a": 3, "b": 4})
    rows = session.exec(select(server.Calculation)).all()
    assert len(rows) == 1
    assert rows[0].result == 12


@pytest.mark.parametrize(
    ("op", "a", "b", "expected"),
    [("add", 1, 2, 3), ("sub", 5, 2, 3), ("mul", 3, 4, 12), ("div", 8, 2, 4)],
)
def test_create_all_operations(client: TestClient, op: str, a: float, b: float, expected: float):
    resp = client.post("/calculations", json={"operation": op, "a": a, "b": b})
    assert resp.status_code == 201
    assert resp.json()["result"] == expected


def test_create_unknown_operation_400(client: TestClient) -> None:
    resp = client.post("/calculations", json={"operation": "pow", "a": 1, "b": 2})
    assert resp.status_code == 400
    assert "Unknown operation: pow" in resp.json()["detail"]


def test_create_divide_by_zero_400(client: TestClient) -> None:
    resp = client.post("/calculations", json={"operation": "div", "a": 1, "b": 0})
    assert resp.status_code == 400
    assert resp.json()["detail"] == "Cannot divide by zero"
    assert client.get("/calculations").json() == []


def test_create_missing_fields_422(client: TestClient) -> None:
    assert client.post("/calculations", json={"operation": "add"}).status_code == 422


def test_list_empty(client: TestClient) -> None:
    resp = client.get("/calculations")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_newest_first(client: TestClient) -> None:
    ids = [
        client.post("/calculations", json={"operation": "add", "a": i, "b": 1}).json()["id"]
        for i in range(3)
    ]
    listed = [c["id"] for c in client.get("/calculations").json()]
    assert listed == list(reversed(ids))


def test_get_calculation(client: TestClient) -> None:
    created = client.post("/calculations", json={"operation": "sub", "a": 5, "b": 2}).json()
    resp = client.get(f"/calculations/{created['id']}")
    assert resp.status_code == 200
    assert resp.json() == created


def test_get_404(client: TestClient) -> None:
    resp = client.get("/calculations/999")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Calculation not found"}


def test_delete_then_404(client: TestClient) -> None:
    created = client.post("/calculations", json={"operation": "add", "a": 1, "b": 1}).json()
    resp = client.delete(f"/calculations/{created['id']}")
    assert resp.status_code == 204
    assert resp.content == b""
    assert client.get(f"/calculations/{created['id']}").status_code == 404
    assert client.delete(f"/calculations/{created['id']}").status_code == 404


def test_delete_404(client: TestClient) -> None:
    assert client.delete("/calculations/999").status_code == 404


def test_tests_are_isolated_between_runs(client: TestClient) -> None:
    """Each test gets a fresh schema, so no rows leak from earlier tests."""
    assert client.get("/calculations").json() == []


def test_calculator_db_not_created() -> None:
    assert not (Path(server.__file__).resolve().parent / "calculator.db").exists()
    assert not Path("calculator.db").exists()
