from unittest.mock import AsyncMock, patch

import pytest

from worker.jobs.process_ingested import process_ingested_event

pytestmark = pytest.mark.unit

PAYLOAD = {
    'user_id': 'u1',
    'mailbox_email': 'm@example.com',
    'provider': 'google',
    'email_id': '11111111-1111-4111-8111-111111111111',
    'occurred_at': '2025-01-01T00:00:00+00:00',
    'source': 'webhook',
}


@pytest.mark.asyncio
async def test_delegates_to_dispatcher():
    with patch(
        'worker.jobs.process_ingested.dispatch_ingest_workflows',
        new=AsyncMock(),
    ) as dispatch:
        await process_ingested_event({**PAYLOAD, 'source': 'backfill', 'read': True})
    dispatch.assert_awaited_once()


@pytest.mark.asyncio
async def test_webhook_dispatches_workflows():
    with patch(
        'worker.jobs.process_ingested.dispatch_ingest_workflows',
        new=AsyncMock(),
    ) as dispatch:
        await process_ingested_event(PAYLOAD)
    dispatch.assert_awaited_once()
