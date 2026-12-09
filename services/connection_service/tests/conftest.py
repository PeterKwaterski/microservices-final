import os
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.constants import INTERNAL_SECRET, USER_EMAIL, USER_ID

os.environ.setdefault("ASYNC_DB_URL", "postgresql+asyncpg://user:pass@localhost:5432/connection_db")
os.environ.setdefault("TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode("ascii"))
os.environ.setdefault("INTERNAL_SERVICE_SECRET", INTERNAL_SECRET)
os.environ.setdefault("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")


@pytest.fixture(autouse=True)
def noop_db_and_kafka(monkeypatch):
    async def _init() -> None:
        return None

    async def _close() -> None:
        return None

    async def _noop_publish(**_kwargs) -> None:
        return None

    monkeypatch.setattr("db.session.init_db", _init)
    monkeypatch.setattr("db.session.close_db", _close)
    monkeypatch.setattr("kafka.producer.publish_connection_changed", _noop_publish)
    monkeypatch.setattr("kafka.producer.close_producer", AsyncMock())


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


@pytest.fixture
def service_headers() -> dict[str, str]:
    return {
        "X-Service-Id": "test-service",
        "X-Internal-Secret": INTERNAL_SECRET,
    }
