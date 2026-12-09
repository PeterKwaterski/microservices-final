import os

os.environ.setdefault("EMAIL_SERVICE_URL", "http://email-service.test")
os.environ.setdefault("TIMEOUT", "5.0")
os.environ.setdefault("AUTH0_DOMAIN", "test.auth0.com")
os.environ.setdefault("AUTH0_API_AUDIENCE", "https://api.test.example")

import pytest
from fastapi.testclient import TestClient

from schemas.emails import UserContext

SAMPLE_EMAIL_ID = "11111111-1111-4111-8111-111111111111"
SAMPLE_THREAD_ID = "22222222-2222-4222-8222-222222222222"
SAMPLE_DRAFT_ID = "33333333-3333-4333-8333-333333333333"
SAMPLE_MESSAGE_ID = "44444444-4444-4444-8444-444444444444"


@pytest.fixture(autouse=True)
def gateway_env(monkeypatch):
    monkeypatch.setenv("EMAIL_SERVICE_URL", "http://email-service.test")
    monkeypatch.setenv("TIMEOUT", "5.0")
    monkeypatch.setenv("AUTH0_DOMAIN", "test.auth0.com")
    monkeypatch.setenv("AUTH0_API_AUDIENCE", "https://api.test.example")
    monkeypatch.setenv("OTEL_TRACING_ENABLED", "false")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    monkeypatch.setenv("PROMETHEUS_URL", "http://prometheus.test")
    monkeypatch.setenv("OTEL_TRACING_ENABLED", "false")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    monkeypatch.setenv("PROMETHEUS_URL", "http://prometheus.test")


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
        "email_id": SAMPLE_EMAIL_ID,
        "thread_id": SAMPLE_THREAD_ID,
        "subject": "Hello",
        "from_address": "from@example.com",
        "to": "to@example.com",
        "snippet": "Hi there",
        "received_at": "2025-01-15T12:00:00Z",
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
        "thread_id": SAMPLE_THREAD_ID,
        "messages": [sample_email_detail],
    }


@pytest.fixture
def sample_send_draft_response() -> dict:
    return {
        "draft_id": SAMPLE_DRAFT_ID,
        "status": "queued",
    }


@pytest.fixture
def sample_draft_detail() -> dict:
    return {
        "draft_id": SAMPLE_DRAFT_ID,
        "thread_id": SAMPLE_THREAD_ID,
        "send_status": "idle",
        "content": {
            "to": "to@example.com",
            "cc": None,
            "bcc": None,
            "subject": "Re: Hello",
            "body_text": "Draft body",
            "body_html": None,
            "reply_id": SAMPLE_EMAIL_ID,
        },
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
