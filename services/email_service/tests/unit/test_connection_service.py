from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from db.models import Draft, EmailConnection
from schemas.emails import DraftSendOverrides
from services.connection_service import resolve_connection_for_send
from tests.constants import SAMPLE_DRAFT_ID, SAMPLE_THREAD_ID, USER_ID

pytestmark = pytest.mark.unit


def _connection(mailbox: str, provider: str = 'google') -> EmailConnection:
    return EmailConnection(
        user_id=USER_ID,
        mailbox_email=mailbox,
        provider=provider,
        status='active',
        encrypted_refresh_token='enc',
    )


@pytest.mark.asyncio
async def test_resolve_connection_honors_override():
    session = MagicMock()
    draft = Draft(
        user_id=USER_ID,
        thread_id=SAMPLE_THREAD_ID,
        draft_id=SAMPLE_DRAFT_ID,
        to_address='other@example.com',
    )
    rows = [_connection('user@example.com'), _connection('work@company.com', 'microsoft')]
    overrides = DraftSendOverrides(mailbox_email='work@company.com')

    with patch(
        'services.connection_service.list_connections',
        new=AsyncMock(return_value=rows),
    ):
        resolved = await resolve_connection_for_send(session, USER_ID, draft, overrides)

    assert resolved.mailbox_email == 'work@company.com'


@pytest.mark.asyncio
async def test_resolve_connection_ambiguous_without_override():
    session = MagicMock()
    draft = Draft(
        user_id=USER_ID,
        thread_id=SAMPLE_THREAD_ID,
        draft_id=SAMPLE_DRAFT_ID,
        to_address='someone@external.com',
    )
    rows = [_connection('a@example.com'), _connection('b@example.com')]

    with patch(
        'services.connection_service.list_connections',
        new=AsyncMock(return_value=rows),
    ):
        with pytest.raises(HTTPException) as exc:
            await resolve_connection_for_send(session, USER_ID, draft, None)

    assert exc.value.status_code == 400
