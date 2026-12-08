"""Shared fixtures: in-memory SQLite so calculator.db is never touched."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import server


@pytest.fixture
def session() -> Iterator[Session]:
    """Function-scoped in-memory database session."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as db_session:
        yield db_session


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    """TestClient (no lifespan run) with get_session overridden."""

    def override() -> Iterator[Session]:
        yield session

    server.app.dependency_overrides[server.get_session] = override
    # Not used as a context manager, so the lifespan (real engine create_all) never runs.
    yield TestClient(server.app)
    server.app.dependency_overrides.clear()
