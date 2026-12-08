"""Shared fixtures: in-memory SQLite so calculator.db is never touched."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import server

REAL_DB = Path(server.__file__).resolve().parent / "calculator.db"


@pytest.fixture
def engine() -> Iterator[object]:
    """Function-scoped in-memory engine with a fresh schema per test."""
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine) -> Iterator[Session]:  # type: ignore[no-untyped-def]
    """A session bound to the in-memory engine."""
    with Session(engine) as s:
        yield s


@pytest.fixture
def client(engine) -> Iterator[TestClient]:  # type: ignore[no-untyped-def]
    """TestClient with get_session overridden.

    Deliberately NOT used as a context manager: that would run the lifespan
    against the real engine and create calculator.db.
    """

    def override() -> Iterator[Session]:
        with Session(engine) as s:
            yield s

    server.app.dependency_overrides[server.get_session] = override
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _no_real_db() -> Iterator[None]:
    """Fail any test that causes calculator.db to be created."""
    existed = REAL_DB.exists()
    yield
    if not existed:
        assert not REAL_DB.exists(), "test created calculator.db"
