from unittest.mock import AsyncMock, MagicMock

import pytest

pytestmark = pytest.mark.integration


def test_list_chats_returns_rows(client, caller_headers):
    mock_session = AsyncMock()
    mock_result = MagicMock()
    mock_result.mappings.return_value.all.return_value = [
        {
            "chat_id": "chat-1",
            "topic": "General",
            "chat_type": "group",
            "last_message_at": None,
        }
    ]
    mock_session.execute = AsyncMock(return_value=mock_result)

    from db.session import get_db

    async def override():
        yield mock_session

    client.app.dependency_overrides[get_db] = override
    try:
        response = client.get("/teams/chats", headers=caller_headers)
    finally:
        client.app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["items"][0]["chat_id"] == "chat-1"
