import os
import uuid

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


class TestArithmetic:
    def test_add(self):
        r = requests.post(f"{BASE}/add", json={"a": 1.5, "b": 2}, timeout=T)
        assert r.status_code == 200 and r.json() == {"result": 3.5}

    def test_subtract(self):
        r = requests.post(f"{BASE}/subtract", json={"a": 5, "b": 8}, timeout=T)
        assert r.status_code == 200 and r.json() == {"result": -3}

    def test_multiply(self):
        r = requests.post(f"{BASE}/multiply", json={"a": 4, "b": 2.5}, timeout=T)
        assert r.status_code == 200 and r.json() == {"result": 10}

    def test_divide(self):
        r = requests.post(f"{BASE}/divide", json={"a": 9, "b": 2}, timeout=T)
        assert r.status_code == 200 and r.json() == {"result": 4.5}

    def test_divide_by_zero(self):
        r = requests.post(f"{BASE}/divide", json={"a": 1, "b": 0}, timeout=T)
        assert r.status_code == 400 and "detail" in r.json()

    def test_invalid_type(self):
        r = requests.post(f"{BASE}/add", json={"a": "x", "b": 1}, timeout=T)
        assert r.status_code == 422

    def test_missing_field(self):
        r = requests.post(f"{BASE}/add", json={"a": 1}, timeout=T)
        assert r.status_code == 422


class TestCalculations:
    def test_create_get_delete(self, calc):
        r = requests.post(f"{BASE}/calculations", json={"operation": "mul", "a": 3, "b": 4}, timeout=T)
        assert r.status_code == 201
        body = r.json()
        calc.append(body["id"])
        assert body["result"] == 12 and body["operation"] == "mul" and body["created_at"]
        g = requests.get(f"{BASE}/calculations/{body['id']}", timeout=T)
        assert g.status_code == 200 and g.json()["id"] == body["id"]
        d = requests.delete(f"{BASE}/calculations/{body['id']}", timeout=T)
        assert d.status_code == 204
        assert requests.get(f"{BASE}/calculations/{body['id']}", timeout=T).status_code == 404

    def test_list_newest_first(self, calc):
        ids = []
        for op in ("add", "sub", "div"):
            r = requests.post(f"{BASE}/calculations", json={"operation": op, "a": 8, "b": 2}, timeout=T)
            assert r.status_code == 201
            ids.append(r.json()["id"])
            calc.append(r.json()["id"])
        lst = requests.get(f"{BASE}/calculations", timeout=T)
        assert lst.status_code == 200
        order = [c["id"] for c in lst.json() if c["id"] in ids]
        assert order == list(reversed(ids))
        stamps = [c["created_at"] for c in lst.json()]
        assert stamps == sorted(stamps, reverse=True)

    def test_unknown_operation(self):
        r = requests.post(f"{BASE}/calculations", json={"operation": f"pow{uuid.uuid4().hex[:4]}", "a": 1, "b": 2}, timeout=T)
        assert r.status_code == 400

    def test_divide_by_zero(self):
        r = requests.post(f"{BASE}/calculations", json={"operation": "div", "a": 1, "b": 0}, timeout=T)
        assert r.status_code == 400

    def test_get_404(self):
        assert requests.get(f"{BASE}/calculations/99999999", timeout=T).status_code == 404

    def test_delete_404(self):
        assert requests.delete(f"{BASE}/calculations/99999999", timeout=T).status_code == 404

    def test_get_invalid_id(self):
        assert requests.get(f"{BASE}/calculations/abc", timeout=T).status_code == 422
