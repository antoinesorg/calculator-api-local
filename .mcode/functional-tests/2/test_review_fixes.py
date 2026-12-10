import os

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
T = 10


@pytest.mark.parametrize("path,body", [
    ("add", {"a": 1e308, "b": 1e308}),
    ("subtract", {"a": -1e308, "b": 1e308}),
    ("multiply", {"a": 1e308, "b": 10}),
    ("divide", {"a": 1e308, "b": 1e-308}),
])
def test_overflow_400(path, body):
    r = requests.post(f"{BASE}/{path}", json=body, timeout=T)
    assert r.status_code == 400, r.text
    assert r.json()["error"]["code"] == "bad_request"


def test_create_overflow_400_not_stored():
    before = requests.get(f"{BASE}/calculations", timeout=T).json()
    body = {"operation": "add", "a": 1e308, "b": 1e308}
    r = requests.post(f"{BASE}/calculations", json=body, timeout=T)
    assert r.status_code == 400, r.text
    assert requests.get(f"{BASE}/calculations", timeout=T).json() == before


def test_unknown_operation_message():
    r = requests.post(f"{BASE}/calculations", json={"operation": "pow", "a": 1, "b": 2}, timeout=T)
    assert r.status_code == 400, r.text
    msg = r.json()["error"]["message"]
    assert msg.startswith("Unknown operation: pow. Use one of: [")


@pytest.mark.parametrize("op", [123, None])
def test_non_string_operation_422(op):
    r = requests.post(f"{BASE}/calculations", json={"operation": op, "a": 1, "b": 2}, timeout=T)
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "validation_error"
