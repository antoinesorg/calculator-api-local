"""Tests for the calculation history (CRUD) endpoints."""


def create(client, operation="add", a=2, b=3):
    return client.post("/calculations", json={"operation": operation, "a": a, "b": b})


def test_create_calculation(client):
    response = create(client)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert (body["operation"], body["a"], body["b"], body["result"]) == ("add", 2, 3, 5)
    assert "created_at" in body


def test_create_divide_by_zero_returns_400(client):
    response = create(client, "div", 1, 0)
    assert response.status_code == 400
    assert response.json()["detail"] == "Cannot divide by zero"


def test_create_invalid_body_returns_422(client):
    response = client.post("/calculations", json={"operation": "add", "a": 1})
    assert response.status_code == 422


def test_list_calculations_empty(client):
    response = client.get("/calculations")
    assert response.status_code == 200
    assert response.json() == []


def test_list_calculations(client):
    create(client, "add", 1, 1)
    create(client, "mul", 2, 4)
    response = client.get("/calculations")
    assert response.status_code == 200
    assert {c["operation"] for c in response.json()} == {"add", "mul"}


def test_get_calculation(client):
    created = create(client, "sub", 5, 2).json()
    response = client.get(f"/calculations/{created['id']}")
    assert response.status_code == 200
    assert response.json()["result"] == 3


def test_get_missing_calculation_returns_404(client):
    response = client.get("/calculations/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Calculation not found"


def test_update_not_supported(client):
    # server.py exposes no update endpoint; history entries are immutable.
    created = create(client).json()
    payload = {"operation": "add", "a": 1, "b": 1}
    assert client.put(f"/calculations/{created['id']}", json=payload).status_code == 405
    assert client.patch(f"/calculations/{created['id']}", json=payload).status_code == 405
    assert client.get(f"/calculations/{created['id']}").json()["result"] == 5


def test_delete_calculation(client):
    created = create(client).json()
    response = client.delete(f"/calculations/{created['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/calculations/{created['id']}").status_code == 404


def test_delete_missing_calculation_returns_404(client):
    assert client.delete("/calculations/999").status_code == 404
