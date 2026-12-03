import os

os.environ.setdefault("EMAIL_SERVICE_URL", "http://email-service.test")
os.environ.setdefault("TIMEOUT", "5.0")
os.environ.setdefault("AUTH0_DOMAIN", "test.auth0.com")
os.environ.setdefault("AUTH0_API_AUDIENCE", "https://api.test.example")

import pytest
from fastapi.testclient import TestClient

from schemas.emails import UserContext


@pytest.fixture(autouse=True)
def gateway_env(monkeypatch):
    monkeypatch.setenv("EMAIL_SERVICE_URL", "http://email-service.test")
    monkeypatch.setenv("TIMEOUT", "5.0")
    monkeypatch.setenv("AUTH0_DOMAIN", "test.auth0.com")
    monkeypatch.setenv("AUTH0_API_AUDIENCE", "https://api.test.example")


@pytest.fixture
def sample_user() -> UserContext:
    return UserContext(
        user_id="auth0|user-1",
        email="user@example.com",
        access_token="test-access-token",
        scopes="read:emails write:emails",
    )


@pytest.fixture
def sample_summary() -> dict:
    return {
        "id": "email-1",
        "thread_id": "thread-1",
        "subject": "Hello",
        "from_address": "from@example.com",
        "to": "to@example.com",
        "snippet": "Hi there",
        "recived_at": "2025-01-15T12:00:00Z",
        "read": False,
    }


@pytest.fixture
def sample_email_detail(sample_summary) -> dict:
    return {
        "summary": sample_summary,
        "cc": "",
        "bcc": "",
        "body_text": "Body",
        "body_html": "<p>Body</p>",
        "attachments": [],
    }


@pytest.fixture
def sample_email_list(sample_summary) -> dict:
    return {
        "items": [sample_summary],
        "total": 1,
        "page": 1,
        "page_size": 20,
    }


@pytest.fixture
def sample_thread(sample_email_detail) -> dict:
    return {
        "thread_id": "thread-1",
        "messages": [sample_email_detail],
    }


@pytest.fixture
def sample_send_draft_response() -> dict:
    return {
        "message_id": "msg-1",
        "status": "queued",
    }


@pytest.fixture
def app_with_auth_override(sample_user):
    from main import app
    from middleware.authentication import get_current_user

    async def _override_user():
        return sample_user

    app.dependency_overrides[get_current_user] = _override_user
    yield app
    app.dependency_overrides.clear()


@pytest.fixture
def client(app_with_auth_override):
    return TestClient(app_with_auth_override)


@pytest.fixture
def client_no_auth():
    from main import app

    return TestClient(app)