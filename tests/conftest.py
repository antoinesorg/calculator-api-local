"""Shared fixtures: TestClient backed by a per-test in-memory SQLite database."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import server


@pytest.fixture
def session() -> Iterator[Session]:
    """Yield a session on a fresh in-memory database (isolated per test)."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    """TestClient with get_session overridden.

    Used without a ``with`` block so the lifespan (which creates tables on the
    real engine and would write calculator.db) never runs.
    """
    server.app.dependency_overrides[server.get_session] = lambda: session
    yield TestClient(server.app)
    server.app.dependency_overrides.clear()
