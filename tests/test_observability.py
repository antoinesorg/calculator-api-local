"""Tests for the /health endpoint and request logging middleware."""

import json
import logging
from collections.abc import Iterator

from pythonjsonlogger.json import JsonFormatter

import server


def _request_records(caplog):
    return [r for r in caplog.records if r.getMessage() == "request completed"]


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_db_failure_returns_503(client):
    class BrokenSession:
        def exec(self, *args, **kwargs):
            raise RuntimeError("db down")

    def broken_session() -> Iterator[BrokenSession]:
        yield BrokenSession()

    server.app.dependency_overrides[server.get_session] = broken_session
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}


def test_request_log_contains_expected_fields(client, caplog):
    with caplog.at_level(logging.INFO, logger="calculator_api"):
        client.post("/add", json={"a": 1, "b": 2}, headers={"X-Request-ID": "abc-123"})
    records = _request_records(caplog)
    assert len(records) == 1
    record = records[0]
    assert record.method == "POST"
    assert record.path == "/add"
    assert record.status == 200
    assert record.request_id == "abc-123"
    assert record.latency_ms >= 0


def test_request_id_echoed_when_provided(client):
    response = client.get("/health", headers={"X-Request-ID": "my-id"})
    assert response.headers["X-Request-ID"] == "my-id"


def test_request_id_generated_when_missing(client, caplog):
    with caplog.at_level(logging.INFO, logger="calculator_api"):
        response = client.get("/health")
    generated = response.headers["X-Request-ID"]
    assert len(generated) == 36
    assert _request_records(caplog)[0].request_id == generated


def test_error_status_is_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="calculator_api"):
        client.post("/divide", json={"a": 1, "b": 0})
    assert _request_records(caplog)[0].status == 400


def test_unhandled_exception_is_logged_and_returns_500_with_request_id(client, caplog, monkeypatch):
    def boom(a, b):
        raise RuntimeError("boom")

    monkeypatch.setattr(server, "add", boom)
    with caplog.at_level(logging.INFO, logger="calculator_api"):
        resp = client.post("/add", json={"a": 1, "b": 2}, headers={"X-Request-ID": "rid-1"})
        resp2 = client.post("/add", json={"a": 1, "b": 2})
    assert resp.status_code == 500
    assert resp.headers["X-Request-ID"] == "rid-1"
    assert resp2.headers["X-Request-ID"]
    failed = [r for r in caplog.records if r.getMessage() == "request failed"]
    assert failed and failed[0].status == 500


def test_json_formatter_output_has_fields():
    formatter = JsonFormatter("%(levelname)s %(message)s")
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "hello", None, None)
    record.request_id = "r1"
    payload = json.loads(formatter.format(record))
    assert payload["message"] == "hello"
    assert payload["request_id"] == "r1"


def test_log_level_env(monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "debug")
    server.configure_logging()
    assert server.logger.level == logging.DEBUG
    monkeypatch.setenv("LOG_LEVEL", "nonsense")
    server.configure_logging()
    assert server.logger.level == logging.INFO
