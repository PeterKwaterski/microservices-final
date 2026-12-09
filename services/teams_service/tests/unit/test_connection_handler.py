from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from worker.jobs.connection_handler import handle_connection_changed

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_handle_connection_changed_ignores_without_teams_cap():
    await handle_connection_changed({"capabilities": ["mail"], "user_id": "u1", "account_key": "a@b.com"})
    # no exception, early return


@pytest.mark.asyncio
async def test_handle_connection_changed_ignores_unlinked():
    await handle_connection_changed(
        {
            "capabilities": ["teams_chat"],
            "user_id": "u1",
            "account_key": "a@b.com",
            "event": "unlinked",
        }
    )


@pytest.mark.asyncio
async def test_handle_connection_changed_runs_backfill():
    payload = {
        "capabilities": ["teams_chat"],
        "user_id": "auth0|u1",
        "account_key": "user@example.com",
        "event": "linked",
    }
    mock_session = AsyncMock()
    mock_cm = MagicMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_cm.__aexit__ = AsyncMock(return_value=False)
    mock_factory = MagicMock(return_value=mock_cm)

    with (
        patch("worker.jobs.connection_handler.init_db", new=AsyncMock()),
        patch("worker.jobs.connection_handler.factory", mock_factory),
        patch(
            "worker.jobs.connection_handler.fetch_tokens",
            new=AsyncMock(
                return_value=MagicMock(refresh_token="rt", access_token=None, account_key="user@example.com")
            ),
        ),
        patch(
            "worker.jobs.connection_handler.microsoft_chat.access_token",
            new=AsyncMock(return_value="graph-token"),
        ),
        patch(
            "worker.jobs.connection_handler.microsoft_chat.list_chats",
            new=AsyncMock(return_value=[{"id": "chat-1", "topic": "General", "chatType": "group"}]),
        ),
        patch(
            "worker.jobs.connection_handler.microsoft_chat.list_messages",
            new=AsyncMock(return_value=[]),
        ),
        patch(
            "worker.jobs.connection_handler.ingest_chat_messages",
            new=AsyncMock(return_value=0),
        ),
    ):
        await handle_connection_changed(payload)

    mock_session.execute.assert_awaited()
    mock_session.commit.assert_awaited_once()
