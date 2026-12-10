"""API tests using FastAPI TestClient and an in-memory SQLite database.

Error responses use the uniform shape {"error": {"code", "message", "details"}}.
"""

import pytest


@pytest.mark.parametrize(
    ("path", "a", "b", "expected"),
    [
        ("/add", 5, 3, 8.0),
        ("/subtract", 5, 3, 2.0),
        ("/multiply", 7, 6, 42.0),
        ("/divide", 9, 3, 3.0),
        ("/add", -1.5, 0.5, -1.0),
    ],
)
def test_calculator_endpoints(client, path, a, b, expected):
    response = client.post(path, json={"a": a, "b": b})
    assert response.status_code == 200
    assert response.json() == {"result": expected}


def test_divide_by_zero_returns_400(client):
    response = client.post("/divide", json={"a": 1, "b": 0})
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "bad_request"
    assert "zero" in error["message"].lower()
    assert error["details"] is None


@pytest.mark.parametrize("path", ["/add", "/subtract", "/multiply", "/divide"])
def test_invalid_body_returns_422(client, path):
    response = client.post(path, json={"a": "x", "b": 1})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_missing_field_returns_422(client):
    assert client.post("/add", json={"a": 1}).status_code == 422


def test_create_calculation(client):
    response = client.post("/calculations", json={"operation": "mul", "a": 7, "b": 6})
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["operation"] == "mul"
    assert body["a"] == 7.0
    assert body["b"] == 6.0
    assert body["result"] == 42.0
    assert "created_at" in body


@pytest.mark.parametrize(
    ("operation", "expected"),
    [("add", 9.0), ("sub", 3.0), ("mul", 18.0), ("div", 2.0)],
)
def test_create_calculation_all_operations(client, operation, expected):
    response = client.post("/calculations", json={"operation": operation, "a": 6, "b": 3})
    assert response.status_code == 201
    assert response.json()["result"] == expected


def test_create_calculation_unknown_operation_returns_400(client):
    response = client.post("/calculations", json={"operation": "pow", "a": 2, "b": 3})
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "unknown_operation"
    assert "pow" in error["message"]
    assert "add" in error["message"]
    assert error["details"][0]["loc"] == ["body", "operation"]


def test_create_calculation_divide_by_zero_returns_400(client):
    response = client.post("/calculations", json={"operation": "div", "a": 1, "b": 0})
    assert response.status_code == 400
    assert client.get("/calculations").json() == []


def test_create_calculation_invalid_body_returns_422(client):
    response = client.post("/calculations", json={"operation": "add", "a": "x", "b": 1})
    assert response.status_code == 422


def test_list_calculations_empty(client):
    response = client.get("/calculations")
    assert response.status_code == 200
    assert response.json() == []


def test_list_calculations_returns_all_newest_first(client):
    client.post("/calculations", json={"operation": "add", "a": 1, "b": 1})
    client.post("/calculations", json={"operation": "sub", "a": 5, "b": 2})
    response = client.get("/calculations")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    assert {item["operation"] for item in items} == {"add", "sub"}
    assert items[0]["created_at"] >= items[1]["created_at"]


def test_get_calculation(client):
    created = client.post("/calculations", json={"operation": "add", "a": 2, "b": 3}).json()
    response = client.get(f"/calculations/{created['id']}")
    assert response.status_code == 200
    assert response.json()["result"] == 5.0
    assert response.json()["id"] == created["id"]


def test_get_calculation_not_found(client):
    response = client.get("/calculations/999")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Calculation not found", "details": None}
    }


def test_get_calculation_invalid_id_returns_422(client):
    assert client.get("/calculations/abc").status_code == 422


def test_delete_calculation(client):
    created = client.post("/calculations", json={"operation": "add", "a": 2, "b": 3}).json()
    response = client.delete(f"/calculations/{created['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/calculations/{created['id']}").status_code == 404


def test_delete_calculation_not_found(client):
    assert client.delete("/calculations/999").status_code == 404


def test_tests_use_in_memory_database(client, engine):
    import server

    assert server.engine is engine
    assert str(engine.url) == "sqlite://"
