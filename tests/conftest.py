"""Shared fixtures: TestClient backed by a per-test in-memory SQLite database."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import server


@pytest.fixture
def session() -> Iterator[Session]:
    """Yield a session on a fresh in-memory database."""
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)
    with Session(test_engine) as db_session:
        yield db_session


@pytest.fixture
def memory_engine(monkeypatch: pytest.MonkeyPatch) -> Engine:
    """Patch server.engine with an empty in-memory engine (calculator.db untouched)."""
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    monkeypatch.setattr(server, "engine", test_engine)
    return test_engine


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    """TestClient with get_session overridden; lifespan is not run (no calculator.db)."""

    def override_get_session() -> Iterator[Session]:
        yield session

    server.app.dependency_overrides[server.get_session] = override_get_session
    # Deliberately not used as a context manager so the lifespan (real engine) never runs.
    yield TestClient(server.app)
    server.app.dependency_overrides.clear()
