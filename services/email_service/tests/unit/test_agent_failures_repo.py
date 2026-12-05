from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from repositories.agent_failures_repo import upsert_failure

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_upsert_failure_inserts_new_row():
    session = MagicMock()
    session.execute = AsyncMock(return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None)))
    session.add = MagicMock()
    session.flush = AsyncMock()
    email_id = uuid4()

    row = await upsert_failure(
        session,
        user_id='user-1',
        email_id=email_id,
        mailbox_email='u@example.com',
        action='pipeline',
        payload={'k': 'v'},
        error='boom',
    )

    session.add.assert_called_once()
    assert row.user_id == 'user-1'
    assert row.email_id == email_id
    assert row.error == 'boom'