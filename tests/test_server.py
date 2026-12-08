"""Tests for every server endpoint."""

from pathlib import Path

import pytest
import sqlalchemy
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, create_engine

import server


@pytest.mark.parametrize(
    ("path", "a", "b", "expected"),
    [
        ("/add", 5, 3, 8.0),
        ("/subtract", 5, 3, 2.0),
        ("/multiply", 7, 6, 42.0),
        ("/divide", 9, 3, 3.0),
    ],
)
def test_calculator_endpoints(
    client: TestClient, path: str, a: float, b: float, expected: float
) -> None:
    resp = client.post(path, json={"a": a, "b": b})
    assert resp.status_code == 200
    assert resp.json() == {"result": expected}


def test_divide_by_zero_returns_400(client: TestClient) -> None:
    resp = client.post("/divide", json={"a": 1, "b": 0})
    assert resp.status_code == 400
    assert resp.json() == {"detail": "Cannot divide by zero"}


def test_calculator_missing_field_returns_422(client: TestClient) -> None:
    assert client.post("/add", json={"a": 1}).status_code == 422


def test_create_calculation(client: TestClient) -> None:
    resp = client.post("/calculations", json={"operation": "mul", "a": 7, "b": 6})
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] == 1
    assert body["operation"] == "mul"
    assert body["a"] == 7.0
    assert body["b"] == 6.0
    assert body["result"] == 42.0
    # created_at comes from the deprecated datetime.utcnow; assert only that it is set.
    assert body["created_at"]


@pytest.mark.parametrize(
    ("operation", "a", "b", "expected"),
    [("add", 1, 2, 3.0), ("sub", 5, 2, 3.0), ("mul", 2, 4, 8.0), ("div", 8, 2, 4.0)],
)
def test_create_calculation_all_operations(
    client: TestClient, operation: str, a: float, b: float, expected: float
) -> None:
    resp = client.post("/calculations", json={"operation": operation, "a": a, "b": b})
    assert resp.status_code == 201
    assert resp.json()["result"] == expected


def test_create_calculation_unknown_operation(client: TestClient) -> None:
    resp = client.post("/calculations", json={"operation": "pow", "a": 1, "b": 2})
    assert resp.status_code == 400
    assert "Unknown operation: pow" in resp.json()["detail"]


def test_create_calculation_divide_by_zero(client: TestClient) -> None:
    resp = client.post("/calculations", json={"operation": "div", "a": 1, "b": 0})
    assert resp.status_code == 400
    assert resp.json() == {"detail": "Cannot divide by zero"}


def test_list_calculations(client: TestClient) -> None:
    assert client.get("/calculations").json() == []
    client.post("/calculations", json={"operation": "add", "a": 1, "b": 2})
    client.post("/calculations", json={"operation": "mul", "a": 2, "b": 3})
    resp = client.get("/calculations")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 2
    assert {i["operation"] for i in items} == {"add", "mul"}


def test_get_calculation(client: TestClient) -> None:
    created = client.post("/calculations", json={"operation": "add", "a": 1, "b": 2}).json()
    resp = client.get(f"/calculations/{created['id']}")
    assert resp.status_code == 200
    assert resp.json() == created


def test_get_calculation_not_found(client: TestClient) -> None:
    resp = client.get("/calculations/999")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Calculation not found"}


def test_delete_calculation(client: TestClient) -> None:
    created = client.post("/calculations", json={"operation": "add", "a": 1, "b": 2}).json()
    resp = client.delete(f"/calculations/{created['id']}")
    assert resp.status_code == 204
    assert client.get(f"/calculations/{created['id']}").status_code == 404


def test_delete_calculation_not_found(client: TestClient) -> None:
    resp = client.delete("/calculations/999")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Calculation not found"}


def test_tests_do_not_touch_calculator_db(client: TestClient) -> None:
    client.post("/calculations", json={"operation": "add", "a": 1, "b": 2})
    assert not Path("calculator.db").exists()


def _memory_engine() -> sqlalchemy.Engine:
    return create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


def test_get_session_yields_session_on_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = _memory_engine()
    monkeypatch.setattr(server, "engine", engine)
    gen = server.get_session()
    session = next(gen)
    assert isinstance(session, Session)
    assert session.bind is engine
    gen.close()


def test_lifespan_creates_tables(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = _memory_engine()
    monkeypatch.setattr(server, "engine", engine)
    with TestClient(server.app):
        pass
    assert "calculation" in sqlalchemy.inspect(engine).get_table_names()


def test_main_uses_port_env(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: dict = {}
    monkeypatch.setattr(server.uvicorn, "run", lambda app, **kw: calls.update(app=app, **kw))
    monkeypatch.setenv("PORT", "9123")
    server.main()
    assert calls == {"app": server.app, "host": "0.0.0.0", "port": 9123}


def test_main_default_port(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: dict = {}
    monkeypatch.setattr(server.uvicorn, "run", lambda app, **kw: calls.update(app=app, **kw))
    monkeypatch.delenv("PORT", raising=False)
    server.main()
    assert calls["port"] == 8000
