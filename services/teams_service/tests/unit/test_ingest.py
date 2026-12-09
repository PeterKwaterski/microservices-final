from datetime import datetime
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from services.ingest import _parse_graph_message, ingest_chat_messages

pytestmark = pytest.mark.unit


def test_parse_graph_message_extracts_fields():
    msg = {
        "id": "pm-1",
        "from": {"user": {"displayName": "Alice"}},
        "body": {"content": "Hello"},
        "createdDateTime": "2025-01-15T12:00:00Z",
    }
    pid, from_a, body, received = _parse_graph_message(msg)
    assert pid == "pm-1"
    assert from_a == "Alice"
    assert body == "Hello"
    assert received.tzinfo is not None


def test_parse_graph_message_skips_invalid_timestamp():
    msg = {"id": "pm-2", "createdDateTime": "not-a-date", "body": {"content": "x"}}
    _pid, _from_a, body, received = _parse_graph_message(msg)
    assert body == "x"
    assert isinstance(received, datetime)


@pytest.mark.asyncio
async def test_ingest_chat_messages_enqueues_new_only():
    session = AsyncMock()
    new_id = uuid4()
    graph_messages = [
        {"id": "m1", "body": {"content": "one"}, "createdDateTime": "2025-01-01T00:00:00Z"},
        {"id": "m2", "body": {"content": "two"}, "createdDateTime": "2025-01-02T00:00:00Z"},
    ]

    with (
        patch(
            "services.ingest.messages_repo.upsert_message",
            new=AsyncMock(side_effect=[(new_id, True), (uuid4(), False)]),
        ),
        patch("services.ingest.outbox_repo.enqueue_ingested", new=AsyncMock()) as enqueue,
    ):
        count = await ingest_chat_messages(
            session,
            user_id="u1",
            account_key="user@example.com",
            chat_id="chat-1",
            graph_messages=graph_messages,
        )

    assert count == 1
    enqueue.assert_awaited_once()


@pytest.mark.asyncio
async def test_ingest_chat_messages_ignores_missing_id():
    session = AsyncMock()
    with patch(
        "services.ingest.messages_repo.upsert_message",
        new=AsyncMock(),
    ) as upsert:
        count = await ingest_chat_messages(
            session,
            user_id="u1",
            account_key="user@example.com",
            chat_id="chat-1",
            graph_messages=[{"body": {"content": "no id"}}],
        )
    assert count == 0
    upsert.assert_not_awaited()
