import os
import time

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
T = 10


@pytest.fixture(autouse=True, scope="module")
def _up():
    r = requests.post(f"{BASE}/add", json={"a": 1, "b": 1}, timeout=T)
    assert r.status_code == 200


@pytest.fixture
def created():
    ids = []

    def make(op="add", a=1, b=2):
        r = requests.post(f"{BASE}/calculations", json={"operation": op, "a": a, "b": b}, timeout=T)
        assert r.status_code == 201, r.text
        ids.append(r.json()["id"])
        return r.json()

    yield make
    for i in ids:
        requests.delete(f"{BASE}/calculations/{i}", timeout=T)


@pytest.mark.parametrize(
    "path,a,b,exp",
    [
        ("add", 1.5, 2, 3.5),
        ("subtract", 5, 8, -3),
        ("multiply", 7, 6, 42),
        ("divide", 9, 3, 3),
    ],
)
def test_arithmetic(path, a, b, exp):
    r = requests.post(f"{BASE}/{path}", json={"a": a, "b": b}, timeout=T)
    assert r.status_code == 200
    assert r.json() == {"result": exp}


def test_divide_by_zero():
    r = requests.post(f"{BASE}/divide", json={"a": 1, "b": 0}, timeout=T)
    assert r.status_code == 400
    assert "zero" in r.json()["detail"].lower()


def test_invalid_input():
    r = requests.post(f"{BASE}/add", json={"a": "x", "b": 1}, timeout=T)
    assert r.status_code == 422


def test_missing_field():
    r = requests.post(f"{BASE}/add", json={"a": 1}, timeout=T)
    assert r.status_code == 422


def test_create_and_get(created):
    c = created("mul", 7, 6)
    assert c["result"] == 42 and c["created_at"]
    r = requests.get(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert r.status_code == 200 and r.json()["id"] == c["id"]


def test_list_newest_first(created):
    a = created("add", 1, 1)
    time.sleep(0.05)
    b = created("sub", 5, 1)
    time.sleep(0.05)
    c = created("mul", 2, 2)
    r = requests.get(f"{BASE}/calculations", timeout=T)
    assert r.status_code == 200
    ids = [x["id"] for x in r.json()]
    assert ids.index(c["id"]) < ids.index(b["id"]) < ids.index(a["id"])


def test_get_not_found():
    assert requests.get(f"{BASE}/calculations/999999", timeout=T).status_code == 404


def test_delete(created):
    c = created()
    r = requests.delete(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert r.status_code == 204
    assert requests.get(f"{BASE}/calculations/{c['id']}", timeout=T).status_code == 404


def test_delete_not_found():
    assert requests.delete(f"{BASE}/calculations/999999", timeout=T).status_code == 404


def test_unknown_operation():
    r = requests.post(f"{BASE}/calculations", json={"operation": "pow", "a": 1, "b": 2}, timeout=T)
    assert r.status_code == 400


def test_create_div_by_zero():
    r = requests.post(f"{BASE}/calculations", json={"operation": "div", "a": 1, "b": 0}, timeout=T)
    assert r.status_code == 400
