import os
from importlib.metadata import version as pkg_version

import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
T = 10


def test_version_returns_package_version():
    r = requests.get(f"{BASE}/version", timeout=T)
    assert r.status_code == 200
    body = r.json()
    assert list(body) == ["version"]
    assert isinstance(body["version"], str) and body["version"]
    assert body["version"] == pkg_version("calculator-api")


def test_version_returns_request_id_generated():
    r = requests.get(f"{BASE}/version", timeout=T)
    assert r.headers.get("X-Request-ID")


def test_version_echoes_request_id():
    r = requests.get(f"{BASE}/version", headers={"X-Request-ID": "ftrun-ver-1"}, timeout=T)
    assert r.headers.get("X-Request-ID") == "ftrun-ver-1"


def test_openapi_version_matches_version_endpoint():
    v = requests.get(f"{BASE}/version", timeout=T).json()["version"]
    spec = requests.get(f"{BASE}/openapi.json", timeout=T).json()
    assert spec["info"]["version"] == v
    assert "/version" in spec["paths"]


def test_version_post_not_allowed():
    assert requests.post(f"{BASE}/version", timeout=T).status_code == 405


def test_health_still_ok():
    r = requests.get(f"{BASE}/health", timeout=T)
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_add_still_works():
    r = requests.post(f"{BASE}/add", json={"a": 2, "b": 3}, timeout=T)
    assert r.status_code == 200 and r.json() == {"result": 5.0}
