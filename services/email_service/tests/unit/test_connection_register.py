from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from middleware.internal_auth import CallerContext
from schemas.connections import RegisterConnectionRequest
from services.connection_service import register_connection
from tests.constants import USER_ID

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_register_connection_enqueues_outbox_not_backfill():
    caller = CallerContext(user_id=USER_ID, email='user@example.com', authorization=None)
    session = MagicMock()
    session.commit = AsyncMock()
    body = RegisterConnectionRequest(
        provider='google',
        mailbox_email='user@example.com',
        refresh_token='refresh',
    )
    fake_row = MagicMock()
    fake_row.mailbox_email = 'user@example.com'
    fake_row.provider = 'google'
    fake_row.status = 'active'
    fake_row.provider_account_id = None
    fake_row.backfill_completed_at = None
    fake_row.backfill_error = None

    with (
        patch(
            'services.connection_service.upsert_connection',
            new=AsyncMock(return_value=fake_row),
        ),
        patch(
            'services.connection_service.enqueue_connection_changed',
            new=AsyncMock(),
        ) as enqueue_mock,
    ):
        result = await register_connection(caller, session, body)

    enqueue_mock.assert_awaited_once()
    assert result.backfill_status == 'started'
