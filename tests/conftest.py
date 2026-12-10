"""Shared fixtures: TestClient backed by an in-memory SQLite database."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import server


@pytest.fixture(name="engine")
def engine_fixture():
    """In-memory engine shared across threads so TestClient sees the same DB."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture(name="client")
def client_fixture(engine, monkeypatch) -> Iterator[TestClient]:
    """TestClient with get_session overridden and the lifespan engine patched."""

    def override_get_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    # The lifespan calls create_all(server.engine); point it at the in-memory DB
    # so calculator.db is never touched.
    monkeypatch.setattr(server, "engine", engine)
    server.app.dependency_overrides[server.get_session] = override_get_session
    with TestClient(server.app) as test_client:
        yield test_client
    server.app.dependency_overrides.clear()
