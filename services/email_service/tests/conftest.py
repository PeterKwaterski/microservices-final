import os
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.constants import (
    ACCESS_TOKEN,
    SAMPLE_DRAFT_ID,
    SAMPLE_EMAIL_ID,
    SAMPLE_THREAD_ID,
    USER_EMAIL,
    USER_ID,
)

os.environ.setdefault("ASYNC_DB_URL", "postgresql+asyncpg://user:pass@localhost:5432/email_db")

from cryptography.fernet import Fernet

os.environ.setdefault("TOKEN_ENCRYPTION_KEY", Fernet.generate_key().decode("ascii"))


@pytest.fixture(autouse=True)
def noop_db_lifecycle(monkeypatch):
    async def _init() -> None:
        return None

    async def _close() -> None:
        return None

    monkeypatch.setattr("db.session.init_db", _init)
    monkeypatch.setattr("db.session.close_db", _close)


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
        "Authorization": f"Bearer {ACCESS_TOKEN}",
    }


@pytest.fixture
def sample_summary_dict() -> dict:
    return {
        "email_id": str(SAMPLE_EMAIL_ID),
        "thread_id": str(SAMPLE_THREAD_ID),
        "subject": "Hello",
        "from_address": "from@example.com",
        "to": "to@example.com",
        "snippet": "Hi there",
        "received_at": datetime(2025, 1, 15, 12, 0, tzinfo=timezone.utc).isoformat(),
        "read": False,
    }


@pytest.fixture
def sample_email_detail_dict(sample_summary_dict) -> dict:
    return {
        "summary": sample_summary_dict,
        "cc": "",
        "bcc": "",
        "body_text": "Body",
        "body_html": "<p>Body</p>",
        "attachments": [],
    }


@pytest.fixture
def sample_thread_dict(sample_email_detail_dict) -> dict:
    return {
        "thread_id": str(SAMPLE_THREAD_ID),
        "messages": [sample_email_detail_dict],
    }


@pytest.fixture
def sample_create_draft_body() -> dict:
    return {"thread_id": str(SAMPLE_THREAD_ID)}


@pytest.fixture
def sample_draft_detail_dict() -> dict:
    return {
        "draft_id": str(SAMPLE_DRAFT_ID),
        "thread_id": str(SAMPLE_THREAD_ID),
        "send_status": "idle",
        "content": {
            "to": "to@example.com",
            "cc": None,
            "bcc": None,
            "subject": "Re: Hello",
            "body_text": "Draft body",
            "body_html": None,
            "reply_id": str(SAMPLE_EMAIL_ID),
        },
    }
