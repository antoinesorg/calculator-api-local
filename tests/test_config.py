import pytest

from config import (
    DEFAULT_DATABASE_URL,
    DEFAULT_HOST,
    DEFAULT_PORT,
    get_database_url,
    get_host,
    get_port,
)


def test_config_uses_defaults_when_env_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    """get_* helpers should fall back to the documented defaults when env vars are unset."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("HOST", raising=False)
    monkeypatch.delenv("PORT", raising=False)

    assert get_database_url() == DEFAULT_DATABASE_URL
    assert get_host() == DEFAULT_HOST
    assert get_port() == DEFAULT_PORT


def test_config_reads_environment_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    """get_* helpers should honor explicit environment variable overrides."""
    monkeypatch.setenv("DATABASE_URL", "sqlite:///test.db")
    monkeypatch.setenv("HOST", "127.0.0.1")
    monkeypatch.setenv("PORT", "9000")

    assert get_database_url() == "sqlite:///test.db"
    assert get_host() == "127.0.0.1"
    assert get_port() == 9000


def test_get_port_falls_back_on_invalid_value(monkeypatch: pytest.MonkeyPatch) -> None:
    """A non-integer PORT should not crash the app and should fall back to the default."""
    # Ensure an obviously invalid port string.
    monkeypatch.setenv("PORT", "not-a-number")

    assert get_port() == DEFAULT_PORT
