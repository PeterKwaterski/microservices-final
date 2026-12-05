from unittest.mock import AsyncMock, patch

import pytest

from worker.jobs.process_ingested import process_ingested_event

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_backfill_read_message_skipped():
    with patch('worker.jobs.process_ingested.email_client.get_email', new=AsyncMock()) as get_email:
        await process_ingested_event(
            {
                'user_id': 'u1',
                'mailbox_email': 'm@example.com',
                'provider': 'google',
                'email_id': '11111111-1111-4111-8111-111111111111',
                'occurred_at': '2025-01-01T00:00:00+00:00',
                'source': 'backfill',
                'read': True,
            }
        )
    get_email.assert_not_awaited()


@pytest.mark.asyncio
async def test_backfill_unread_message_processed():
    with (
        patch('worker.jobs.process_ingested.email_client.get_email', new=AsyncMock()) as get_email,
        patch(
            'services.classify.classify_email',
            new=AsyncMock(side_effect=RuntimeError('stop')),
        ),
        patch('worker.jobs.process_ingested.get_llm_provider'),
        patch(
            'worker.jobs.process_ingested.record_pipeline_failure',
            new=AsyncMock(),
        ),
    ):
        get_email.return_value = AsyncMock()
        await process_ingested_event(
            {
                'user_id': 'u1',
                'mailbox_email': 'm@example.com',
                'provider': 'google',
                'email_id': '11111111-1111-4111-8111-111111111111',
                'occurred_at': '2025-01-01T00:00:00+00:00',
                'source': 'backfill',
                'read': False,
            }
        )
    get_email.assert_awaited_once()