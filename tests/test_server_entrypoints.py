"""Tests for server.py entry points: get_session, lifespan and main."""

import asyncio
from collections.abc import Generator
from typing import cast

import pytest
from sqlalchemy import Engine, inspect
from sqlmodel import Session

import server


def test_get_session_yields_session(memory_engine: Engine) -> None:
    gen = cast(Generator[Session, None, None], server.get_session())
    db_session = next(gen)
    assert isinstance(db_session, Session)
    gen.close()


def test_lifespan_creates_tables(memory_engine: Engine) -> None:
    async def run() -> None:
        async with server.lifespan(server.app):
            pass

    asyncio.run(run())
    assert "calculation" in inspect(memory_engine).get_table_names()


def test_main_reads_port(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[object, str, int]] = []

    def fake_run(app: object, host: str, port: int) -> None:
        calls.append((app, host, port))

    monkeypatch.setattr(server.uvicorn, "run", fake_run)
    monkeypatch.setenv("PORT", "9123")
    server.main()
    monkeypatch.delenv("PORT")
    server.main()
    assert calls == [(server.app, "0.0.0.0", 9123), (server.app, "0.0.0.0", 8000)]
