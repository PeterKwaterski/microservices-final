import asyncio
import os
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.constants import INTERNAL_SECRET, USER_ID

os.environ.setdefault("ASYNC_DB_URL", "postgresql+asyncpg://user:pass@localhost:5432/github_db")
os.environ.setdefault("INTERNAL_SERVICE_SECRET", INTERNAL_SECRET)
os.environ.setdefault("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
os.environ.setdefault("GITHUB_WEBHOOK_SECRET", "")


@pytest.fixture(autouse=True)
def noop_db_and_poll(monkeypatch):
    async def _init() -> None:
        return None

    async def _idle_poll(stop_event: asyncio.Event, interval_sec: int = 300) -> None:
        await stop_event.wait()

    monkeypatch.setattr("db.session.init_db", _init)
    monkeypatch.setattr("worker.poll_issues.run_poll_loop", _idle_poll)


@pytest.fixture
def app():
    from main import app as fastapi_app

    return fastapi_app


@pytest.fixture
def client(app):
    from db.session import get_db

    mock_session = AsyncMock(spec=AsyncSession)
    mock_session.commit = AsyncMock()
    mock_session.execute = AsyncMock()

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        yield mock_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        test_client.mock_session = mock_session  # type: ignore[attr-defined]
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def caller_headers() -> dict[str, str]:
    return {"X-User-Id": USER_ID}
