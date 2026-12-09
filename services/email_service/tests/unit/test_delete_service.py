from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from middleware.internal_auth import CallerContext, require_user_action
from providers.google.mapper import infer_gmail_folder_name
from providers.types import TRASH_FOLDER
from services.delete_service import delete_message

pytestmark = pytest.mark.unit
CALLER = CallerContext(user_id='u1', email=None, authorization=None)


@pytest.mark.asyncio
async def test_user_action_guard_rejects_requests_without_the_gateway_token(monkeypatch):
    import config

    monkeypatch.setattr(config, 'USER_ACTION_SECRET', 'gateway-only')
    for token in (None, '', 'agent-guess'):
        with pytest.raises(HTTPException) as exc:
            await require_user_action(token)
        assert exc.value.status_code == 403
    await require_user_action('gateway-only')  # the gateway's token is accepted


@pytest.mark.asyncio
async def test_user_action_guard_denies_everything_when_not_configured(monkeypatch):
    import config

    monkeypatch.setattr(config, 'USER_ACTION_SECRET', '')
    with pytest.raises(HTTPException):
        await require_user_action('')


@pytest.mark.asyncio
async def test_delete_trashes_at_provider_then_soft_deletes():
    email_id = uuid4()
    row = MagicMock()
    row.summary.provider_message_id = 'gm-1'
    row.summary.connection_mailbox_email = 'me@example.com'
    conn = MagicMock()
    conn.connection.status = 'active'
    conn.connection.provider = 'google'
    provider = MagicMock(trash_message=AsyncMock())
    session = MagicMock(commit=AsyncMock())
    calls: list[str] = []
    provider.trash_message.side_effect = lambda **_: calls.append('provider')

    async def soft_delete(*_a, **kw):
        calls.append('db')
        assert kw['source'] == 'user'

    with (
        patch('services.delete_service.get_email', new=AsyncMock(return_value=row)),
        patch('services.delete_service.get_connection', new=AsyncMock(return_value=conn)),
        patch('services.delete_service.get_mail_provider', return_value=provider),
        patch('services.delete_service.apply_deleted_message', new=soft_delete),
    ):
        result = await delete_message(CALLER, session, email_id)

    assert result.status == 'deleted'
    assert calls == ['provider', 'db']  # provider first: a provider failure changes nothing here
    session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_delete_leaves_database_alone_when_provider_fails():
    row = MagicMock()
    row.summary.provider_message_id = 'gm-1'
    row.summary.connection_mailbox_email = 'me@example.com'
    conn = MagicMock()
    conn.connection.status = 'active'
    provider = MagicMock(trash_message=AsyncMock(side_effect=RuntimeError('gmail down')))
    soft_delete = AsyncMock()
    with (
        patch('services.delete_service.get_email', new=AsyncMock(return_value=row)),
        patch('services.delete_service.get_connection', new=AsyncMock(return_value=conn)),
        patch('services.delete_service.get_mail_provider', return_value=provider),
        patch('services.delete_service.apply_deleted_message', new=soft_delete),
    ):
        with pytest.raises(RuntimeError):
            await delete_message(CALLER, MagicMock(commit=AsyncMock()), uuid4())
    soft_delete.assert_not_awaited()


def test_gmail_trash_label_maps_to_trash_folder():
    # Sync must see trashed mail as deleted, or a label-change notification would restore it.
    assert infer_gmail_folder_name(['TRASH', 'INBOX', 'UNREAD']) == TRASH_FOLDER
