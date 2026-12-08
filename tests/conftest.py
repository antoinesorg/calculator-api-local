"""Shared fixtures: TestClient backed by an in-memory SQLite database."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import server


@pytest.fixture()
def session() -> Iterator[Session]:
    """Function-scoped in-memory database session (fresh schema per test)."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as db_session:
        yield db_session


@pytest.fixture()
def client(session: Session) -> Iterator[TestClient]:
    """TestClient with get_session overridden; lifespan is not run so calculator.db is untouched."""

    def override_get_session() -> Iterator[Session]:
        yield session

    server.app.dependency_overrides[server.get_session] = override_get_session
    # Not used as a context manager: the lifespan (which targets the real engine) never runs.
    yield TestClient(server.app)
    server.app.dependency_overrides.clear()
