"""Application configuration utilities for the Calculator API."""

from __future__ import annotations

import os


DEFAULT_DATABASE_URL = "sqlite:///calculator.db"
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8000


def get_database_url() -> str:
    """Return the configured database URL, or a sensible default."""
    return os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)


def get_host() -> str:
    """Return the configured server host, or the default."""
    return os.environ.get("HOST", DEFAULT_HOST)


def get_port() -> int:
    """Return the configured server port, or the default."""
    port_str = os.environ.get("PORT")
    if port_str is None:
        return DEFAULT_PORT
    try:
        return int(port_str)
    except ValueError:
        # Fall back to the default if PORT is not an integer.
        return DEFAULT_PORT

