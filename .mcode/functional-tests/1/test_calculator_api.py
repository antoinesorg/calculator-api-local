import os

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
T = 10


@pytest.fixture(autouse=True, scope="module")
def _up():
    r = requests.post(f"{BASE}/add", json={"a": 1, "b": 2}, timeout=T)
    assert r.status_code == 200


@pytest.fixture
def calc():
    ids = []
    yield ids
    for i in ids:
        requests.delete(f"{BASE}/calculations/{i}", timeout=T)


def test_add():
    r = requests.post(f"{BASE}/add", json={"a": 1.5, "b": 2}, timeout=T)
    assert r.status_code == 200 and r.json() == {"result": 3.5}


def test_subtract():
    r = requests.post(f"{BASE}/subtract", json={"a": 5, "b": 8}, timeout=T)
    assert r.status_code == 200 and r.json() == {"result": -3.0}


def test_multiply():
    r = requests.post(f"{BASE}/multiply", json={"a": 4, "b": 2.5}, timeout=T)
    assert r.status_code == 200 and r.json() == {"result": 10.0}


def test_divide():
    r = requests.post(f"{BASE}/divide", json={"a": 9, "b": 3}, timeout=T)
    assert r.status_code == 200 and r.json() == {"result": 3.0}


def test_divide_by_zero():
    r = requests.post(f"{BASE}/divide", json={"a": 1, "b": 0}, timeout=T)
    assert r.status_code == 400
    assert "zero" in r.json()["detail"].lower()


def test_add_invalid_type():
    r = requests.post(f"{BASE}/add", json={"a": "x", "b": 1}, timeout=T)
    assert r.status_code == 422


def test_add_missing_field():
    r = requests.post(f"{BASE}/add", json={"a": 1}, timeout=T)
    assert r.status_code == 422


def test_create_calculation(calc):
    r = requests.post(f"{BASE}/calculations", json={"operation": "mul", "a": 3, "b": 4}, timeout=T)
    assert r.status_code == 201
    body = r.json()
    calc.append(body["id"])
    assert body["result"] == 12.0 and body["operation"] == "mul" and "created_at" in body


def test_create_unknown_operation():
    r = requests.post(f"{BASE}/calculations", json={"operation": "pow", "a": 3, "b": 4}, timeout=T)
    assert r.status_code == 400
    assert "Unknown operation" in r.json()["detail"]


def test_create_div_by_zero():
    r = requests.post(f"{BASE}/calculations", json={"operation": "div", "a": 3, "b": 0}, timeout=T)
    assert r.status_code == 400


def test_list_and_get_calculation(calc):
    payload = {"operation": "add", "a": 1, "b": 2}
    c = requests.post(f"{BASE}/calculations", json=payload, timeout=T).json()
    calc.append(c["id"])
    lst = requests.get(f"{BASE}/calculations", timeout=T)
    assert lst.status_code == 200
    assert c["id"] in [x["id"] for x in lst.json()]
    g = requests.get(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert g.status_code == 200 and g.json()["result"] == 3.0


def test_get_not_found():
    r = requests.get(f"{BASE}/calculations/99999999", timeout=T)
    assert r.status_code == 404


def test_delete_calculation_then_gone():
    payload = {"operation": "sub", "a": 1, "b": 2}
    c = requests.post(f"{BASE}/calculations", json=payload, timeout=T).json()
    d = requests.delete(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert d.status_code == 204
    assert requests.get(f"{BASE}/calculations/{c['id']}", timeout=T).status_code == 404


def test_delete_not_found():
    r = requests.delete(f"{BASE}/calculations/99999999", timeout=T)
    assert r.status_code == 404
