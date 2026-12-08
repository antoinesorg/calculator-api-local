import os

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
T = 10


def post(path, body):
    return requests.post(BASE + path, json=body, timeout=T)


@pytest.fixture(autouse=True, scope="module")
def _up():
    try:
        requests.post(BASE + "/add", json={"a": 1, "b": 2}, timeout=T)
    except requests.ConnectionError:
        pytest.fail("server not running")


@pytest.mark.parametrize("path,a,b,exp", [
    ("/add", 2, 3, 5), ("/subtract", 5, 3, 2), ("/multiply", 4, 3, 12), ("/divide", 9, 3, 3),
])
def test_calc_happy(path, a, b, exp):
    r = post(path, {"a": a, "b": b})
    assert r.status_code == 200
    assert r.json() == {"result": exp}


def test_divide_by_zero():
    assert post("/divide", {"a": 1, "b": 0}).status_code == 400


def test_add_missing_field():
    assert post("/add", {"a": 1}).status_code == 422


def test_add_invalid_type():
    assert post("/add", {"a": "x", "b": 1}).status_code == 422


@pytest.fixture
def created():
    ids = []
    yield ids
    for i in ids:
        requests.delete(f"{BASE}/calculations/{i}", timeout=T)


def test_crud_round_trip(created):
    r = post("/calculations", {"operation": "add", "a": 1.5, "b": 2})
    assert r.status_code == 201
    c = r.json()
    created.append(c["id"])
    assert c["result"] == 3.5 and c["operation"] == "add" and c["created_at"]
    lst = requests.get(BASE + "/calculations", timeout=T)
    assert lst.status_code == 200
    assert c["id"] in [x["id"] for x in lst.json()]
    g = requests.get(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert g.status_code == 200 and g.json()["id"] == c["id"]
    d = requests.delete(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert d.status_code == 204
    assert requests.get(f"{BASE}/calculations/{c['id']}", timeout=T).status_code == 404
    assert requests.delete(f"{BASE}/calculations/{c['id']}", timeout=T).status_code == 404


@pytest.mark.parametrize("op,a,b,exp", [("sub", 5, 2, 3), ("mul", 3, 4, 12), ("div", 8, 2, 4)])
def test_create_ops(created, op, a, b, exp):
    r = post("/calculations", {"operation": op, "a": a, "b": b})
    assert r.status_code == 201
    created.append(r.json()["id"])
    assert r.json()["result"] == exp


def test_create_unknown_op():
    assert post("/calculations", {"operation": "pow", "a": 1, "b": 2}).status_code == 400


def test_create_div_zero():
    assert post("/calculations", {"operation": "div", "a": 1, "b": 0}).status_code == 400


def test_create_missing_field():
    assert post("/calculations", {"operation": "add", "a": 1}).status_code == 422


def test_get_not_found():
    assert requests.get(BASE + "/calculations/99999999", timeout=T).status_code == 404


def test_delete_not_found():
    assert requests.delete(BASE + "/calculations/99999999", timeout=T).status_code == 404


def test_get_invalid_id():
    assert requests.get(BASE + "/calculations/abc", timeout=T).status_code == 422
