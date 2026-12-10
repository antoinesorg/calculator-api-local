"""Tests for the /version endpoint."""

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as package_version

import server


def test_version_status_and_shape(client):
    response = client.get("/version")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"version"}
    assert isinstance(body["version"], str)
    assert body["version"]


def test_version_matches_package_metadata(client):
    try:
        expected = package_version("calculator-api")
    except PackageNotFoundError:
        expected = "unknown"
    assert client.get("/version").json() == {"version": expected}


def test_version_matches_app_version(client):
    assert client.get("/version").json()["version"] == server.app.version


def test_get_app_version_falls_back_to_unknown(monkeypatch):
    def missing(name):
        raise server.PackageNotFoundError(name)

    monkeypatch.setattr(server, "package_version", missing)
    assert server.get_app_version() == "unknown"
