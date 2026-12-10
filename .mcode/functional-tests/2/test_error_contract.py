import os

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
T = 10
ARITH = ["add", "subtract", "multiply", "divide"]


def assert_error(r, status, code):
    assert r.status_code == status, r.text
    body = r.json()
    assert set(body.keys()) == {"error"}
    err = body["error"]
    assert set(err.keys()) == {"code", "message", "details"}
    assert err["code"] == code
    assert isinstance(err["message"], str) and err["message"]
    return err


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


@pytest.mark.parametrize("path", ARITH)
def test_happy_path_still_works(path):
    r = requests.post(f"{BASE}/{path}", json={"a": 6, "b": 3}, timeout=T)
    assert r.status_code == 200
    assert "result" in r.json()


@pytest.mark.parametrize("path", ARITH)
def test_wrong_type_422(path):
    r = requests.post(f"{BASE}/{path}", json={"a": "x", "b": 1}, timeout=T)
    err = assert_error(r, 422, "validation_error")
    assert isinstance(err["details"], list) and err["details"]


@pytest.mark.parametrize("path", ARITH)
def test_missing_field_422(path):
    r = requests.post(f"{BASE}/{path}", json={"a": 1}, timeout=T)
    assert_error(r, 422, "validation_error")


@pytest.mark.parametrize("path", ARITH)
def test_extra_field_422(path):
    r = requests.post(f"{BASE}/{path}", json={"a": 1, "b": 2, "c": 3}, timeout=T)
    assert_error(r, 422, "validation_error")


@pytest.mark.parametrize("path", ARITH)
@pytest.mark.parametrize("bad", ["NaN", "Infinity", "-Infinity"])
def test_nan_inf_422(path, bad):
    r = requests.post(
        f"{BASE}/{path}",
        data='{"a": %s, "b": 1}' % bad,
        headers={"Content-Type": "application/json"},
        timeout=T,
    )
    assert_error(r, 422, "validation_error")


def test_malformed_json_422():
    r = requests.post(
        f"{BASE}/add", data="{not json", headers={"Content-Type": "application/json"}, timeout=T
    )
    assert_error(r, 422, "validation_error")


def test_divide_by_zero_400():
    r = requests.post(f"{BASE}/divide", json={"a": 1, "b": 0}, timeout=T)
    err = assert_error(r, 400, "bad_request")
    assert "zero" in err["message"].lower()


def test_create_div_by_zero_400():
    r = requests.post(f"{BASE}/calculations", json={"operation": "div", "a": 1, "b": 0}, timeout=T)
    assert_error(r, 400, "bad_request")


def test_create_unknown_operation_400():
    r = requests.post(f"{BASE}/calculations", json={"operation": "pow", "a": 1, "b": 2}, timeout=T)
    assert_error(r, 400, "unknown_operation")


def test_create_missing_operation_422():
    r = requests.post(f"{BASE}/calculations", json={"a": 1, "b": 2}, timeout=T)
    assert_error(r, 422, "validation_error")


def test_create_extra_field_422():
    r = requests.post(
        f"{BASE}/calculations", json={"operation": "add", "a": 1, "b": 2, "result": 9}, timeout=T
    )
    assert_error(r, 422, "validation_error")


def test_create_nan_422():
    r = requests.post(
        f"{BASE}/calculations",
        data='{"operation":"add","a":NaN,"b":1}',
        headers={"Content-Type": "application/json"},
        timeout=T,
    )
    assert_error(r, 422, "validation_error")


def test_create_wrong_type_422():
    r = requests.post(
        f"{BASE}/calculations", json={"operation": "add", "a": "x", "b": 1}, timeout=T
    )
    assert_error(r, 422, "validation_error")


def test_create_get_delete_roundtrip(created):
    c = created("mul", 7, 6)
    assert c["result"] == 42
    r = requests.get(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert r.status_code == 200 and r.json()["id"] == c["id"]
    r = requests.get(f"{BASE}/calculations", timeout=T)
    assert r.status_code == 200 and any(x["id"] == c["id"] for x in r.json())
    r = requests.delete(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert r.status_code == 204
    r = requests.get(f"{BASE}/calculations/{c['id']}", timeout=T)
    assert_error(r, 404, "not_found")


def test_get_missing_404():
    assert_error(requests.get(f"{BASE}/calculations/99999999", timeout=T), 404, "not_found")


def test_delete_missing_404():
    assert_error(requests.delete(f"{BASE}/calculations/99999999", timeout=T), 404, "not_found")


def test_get_non_integer_id_422():
    assert_error(requests.get(f"{BASE}/calculations/abc", timeout=T), 422, "validation_error")


def test_unknown_route_404():
    assert_error(requests.get(f"{BASE}/nope", timeout=T), 404, "not_found")


def test_wrong_method_405():
    assert_error(requests.get(f"{BASE}/add", timeout=T), 405, "method_not_allowed")


def test_wrong_method_calculations_405():
    assert_error(
        requests.put(f"{BASE}/calculations", json={}, timeout=T), 405, "method_not_allowed"
    )
