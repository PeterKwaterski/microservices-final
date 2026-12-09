from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from tests.constants import SAMPLE_MESSAGE_ID

pytestmark = pytest.mark.integration


def test_list_messages_returns_page(client, caller_headers):
    items = [
        {
            "message_id": SAMPLE_MESSAGE_ID,
            "chat_id": "chat-1",
            "provider_message_id": "pm-1",
            "from_address": "Alice",
            "body_text": "Hi",
            "received_at": "2025-01-01T00:00:00+00:00",
            "agent_status": "none",
        }
    ]
    with patch(
        "routes.messages.messages_repo.list_messages",
        new=AsyncMock(return_value=(items, 1)),
    ):
        response = client.get("/teams/messages", headers=caller_headers, params={"page": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["message_id"] == str(SAMPLE_MESSAGE_ID)


def test_get_message_not_found(client, caller_headers):
    with patch(
        "routes.messages.messages_repo.get_message",
        new=AsyncMock(return_value=None),
    ):
        response = client.get(
            f"/teams/messages/{SAMPLE_MESSAGE_ID}",
            headers=caller_headers,
        )

    assert response.status_code == 404


def test_get_message_returns_row(client, caller_headers):
    row = {
        "message_id": SAMPLE_MESSAGE_ID,
        "chat_id": "chat-1",
        "provider_message_id": "pm-1",
        "from_address": "Alice",
        "body_text": "Hi",
        "received_at": "2025-01-01T00:00:00+00:00",
        "agent_status": "none",
    }
    with patch(
        "routes.messages.messages_repo.get_message",
        new=AsyncMock(return_value=row),
    ):
        response = client.get(
            f"/teams/messages/{SAMPLE_MESSAGE_ID}",
            headers=caller_headers,
        )

    assert response.status_code == 200
    assert response.json()["message_id"] == str(SAMPLE_MESSAGE_ID)


def test_set_agent_status_rejects_invalid(client, caller_headers):
    response = client.post(
        f"/teams/messages/{SAMPLE_MESSAGE_ID}/agent-status",
        headers=caller_headers,
        json={"status": "bogus"},
    )
    assert response.status_code == 400


def test_set_agent_status_updates(client, caller_headers):
    with patch(
        "routes.messages.messages_repo.set_agent_status",
        new=AsyncMock(),
    ):
        response = client.post(
            f"/teams/messages/{uuid4()}/agent-status",
            headers=caller_headers,
            json={"status": "needs_attention"},
        )

    assert response.status_code == 200
    assert response.json()["agent_status"] == "needs_attention"
