import os
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.constants import USER_EMAIL, USER_ID

os.environ.setdefault("ASYNC_DB_URL", "postgresql+asyncpg://user:pass@localhost:5432/teams_db")


@pytest.fixture(autouse=True)
def noop_db_lifecycle(monkeypatch):
    async def _init() -> None:
        return None

    monkeypatch.setattr("db.session.init_db", _init)


@pytest.fixture
def app():
    from main import app as fastapi_app

    return fastapi_app


@pytest.fixture
def client(app):
    from db.session import get_db

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        yield AsyncMock(spec=AsyncSession)

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def caller_headers() -> dict[str, str]:
    return {
        "X-User-Id": USER_ID,
        "X-User-Email": USER_EMAIL,
    }
