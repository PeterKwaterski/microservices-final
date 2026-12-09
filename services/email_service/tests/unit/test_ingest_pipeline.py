from unittest.mock import AsyncMock, patch

import pytest

from providers.types import IngestedMessage
from repositories.emails_repo import SoftDeleteResult, UpsertIngestedResult
from services.ingest_pipeline import apply_deleted_message, apply_ingested_message
from tests.constants import USER_ID

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_apply_ingested_message_enqueues_on_insert():
    session = AsyncMock()
    message = IngestedMessage(
        provider_message_id='m1',
        provider_thread_key='t1',
        folder='INBOX',
        subject='Hi',
        from_address='a@b.com',
        to_address='c@d.com',
        cc=None,
        bcc=None,
        snippet='Hi',
        body_text='Hi',
        body_html=None,
        received_at=__import__('datetime').datetime.now(__import__('datetime').UTC),
        read=False,
    )
    from uuid import uuid4

    with (
        patch(
            'services.ingest_pipeline.upsert_ingested_message',
            new=AsyncMock(return_value=UpsertIngestedResult(email_id=uuid4(), change='inserted')),
        ),
        patch(
            'services.ingest_pipeline.enqueue_outbox_event',
            new=AsyncMock(),
        ) as enqueue_mock,
    ):
        inserted = await apply_ingested_message(
            session,
            user_id=USER_ID,
            mailbox_email='user@example.com',
            provider='google',
            message=message,
            source='webhook',
        )

    assert inserted is True
    enqueue_mock.assert_awaited_once()


@pytest.mark.asyncio
async def test_apply_deleted_message_enqueues_on_delete():
    from uuid import uuid4

    session = AsyncMock()
    email_id = uuid4()
    with (
        patch(
            'services.ingest_pipeline.soft_delete_message',
            new=AsyncMock(return_value=SoftDeleteResult(email_id=email_id, deleted=True)),
        ),
        patch(
            'services.ingest_pipeline.enqueue_outbox_event',
            new=AsyncMock(),
        ) as enqueue_mock,
    ):
        deleted = await apply_deleted_message(
            session,
            user_id=USER_ID,
            mailbox_email='user@example.com',
            provider='google',
            provider_message_id='m1',
            source='sync',
        )

    assert deleted is True
    enqueue_mock.assert_awaited_once()
