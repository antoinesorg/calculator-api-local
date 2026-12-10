import glob
import json
import os
import time
import uuid

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
T = 10
LOG_GLOB = os.environ.get("APP_STDERR_LOG", "/l2l/mcode/lifecycle/target/runs/*_run_stderr.log")


def _log_lines():
    files = sorted(glob.glob(LOG_GLOB), key=os.path.getmtime)
    if not files:
        pytest.skip("no stderr log available")
    out = []
    for line in open(files[-1], errors="replace"):
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def _find(rid, tries=10):
    for _ in range(tries):
        m = [ln for ln in _log_lines() if ln.get("request_id") == rid]
        if m:
            return m
        time.sleep(0.3)
    return []


def test_health_ok():
    r = requests.get(f"{BASE}/health", timeout=T)
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_health_post_not_allowed():
    assert requests.post(f"{BASE}/health", timeout=T).status_code == 405


def test_request_id_echoed():
    rid = f"ftrun-{uuid.uuid4()}"
    r = requests.get(f"{BASE}/health", headers={"X-Request-ID": rid}, timeout=T)
    assert r.headers["X-Request-ID"] == rid


def test_request_id_generated():
    r = requests.get(f"{BASE}/health", timeout=T)
    rid = r.headers.get("X-Request-ID")
    assert rid and uuid.UUID(rid)
    r2 = requests.get(f"{BASE}/health", timeout=T)
    assert r2.headers["X-Request-ID"] != rid


def test_request_id_on_error_response():
    rid = f"ftrun-{uuid.uuid4()}"
    r = requests.post(
        f"{BASE}/divide", json={"a": 1, "b": 0}, headers={"X-Request-ID": rid}, timeout=T
    )
    assert r.status_code == 400
    assert r.headers["X-Request-ID"] == rid


def test_json_log_line_fields():
    rid = f"ftrun-{uuid.uuid4()}"
    requests.post(f"{BASE}/add", json={"a": 1, "b": 2}, headers={"X-Request-ID": rid}, timeout=T)
    m = _find(rid)
    assert m, "no JSON log line with request_id"
    ln = m[-1]
    assert ln["method"] == "POST" and ln["path"] == "/add" and ln["status"] == 200
    assert isinstance(ln["latency_ms"], (int, float)) and ln["latency_ms"] >= 0


def test_log_records_404_status():
    rid = f"ftrun-{uuid.uuid4()}"
    r = requests.get(f"{BASE}/calculations/99999999", headers={"X-Request-ID": rid}, timeout=T)
    assert r.status_code == 404
    m = _find(rid)
    assert m and m[-1]["status"] == 404 and m[-1]["method"] == "GET"


def test_calculations_still_work():
    r = requests.post(f"{BASE}/calculations", json={"operation": "mul", "a": 3, "b": 4}, timeout=T)
    assert r.status_code == 201
    cid = r.json()["id"]
    try:
        assert r.json()["result"] == 12
        assert requests.get(f"{BASE}/calculations/{cid}", timeout=T).status_code == 200
        assert any(c["id"] == cid for c in requests.get(f"{BASE}/calculations", timeout=T).json())
    finally:
        assert requests.delete(f"{BASE}/calculations/{cid}", timeout=T).status_code == 204
    assert requests.get(f"{BASE}/calculations/{cid}", timeout=T).status_code == 404


def test_invalid_operation_400():
    r = requests.post(f"{BASE}/calculations", json={"operation": "pow", "a": 1, "b": 2}, timeout=T)
    assert r.status_code == 400
