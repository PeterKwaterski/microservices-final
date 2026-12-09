from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from providers.google.provider import GoogleMailProvider


@pytest.mark.asyncio
async def test_limited_backfill_uses_mailbox_wide_recent_list():
    provider = GoogleMailProvider()
    client = MagicMock()
    client.refresh_if_needed = AsyncMock(return_value=('access', None, None))
    client.list_recent_message_ids = AsyncMock(
        return_value={'messages': [{'id': 'msg-1'}], 'nextPageToken': None}
    )
    client.get_message = AsyncMock(
        return_value={
            'id': 'msg-1',
            'threadId': 't1',
            'labelIds': ['INBOX', 'UNREAD'],
            'snippet': 'hello',
            'internalDate': '1700000000000',
            'payload': {'headers': [], 'parts': []},
        }
    )
    client.list_labels = AsyncMock()

    with patch('providers.google.provider.GmailClient.from_tokens', return_value=client):
        messages = []
        async for msg in provider.backfill_mailbox(
            mailbox_email='user@example.com',
            refresh_token='rt',
            access_token='at',
            access_token_expires_at=None,
            on_token_update=AsyncMock(),
            max_messages=1,
        ):
            messages.append(msg)

    assert len(messages) == 1
    assert messages[0].folder == 'INBOX'
    client.list_recent_message_ids.assert_awaited()
    client.list_labels.assert_not_awaited()
