"""Shared pytest fixtures."""

import pytest
from fastapi.testclient import TestClient

from server import app


@pytest.fixture
def client() -> TestClient:
    """TestClient bound to the app without running the lifespan (no database is created)."""
    return TestClient(app)
