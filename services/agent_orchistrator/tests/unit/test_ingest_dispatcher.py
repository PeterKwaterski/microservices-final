from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.ingest_dispatcher import dispatch_ingest_workflows

pytestmark = pytest.mark.unit

EVENT = {
    'user_id': 'u1',
    'mailbox_email': 'm@example.com',
    'email_id': '11111111-1111-4111-8111-111111111111',
    'provider': 'google',
    'occurred_at': '2025-01-01T00:00:00+00:00',
    'source': 'webhook',
}


@pytest.mark.asyncio
async def test_backfill_read_skips_before_db():
    with patch('services.ingest_dispatcher._ensure_engine') as ensure:
        await dispatch_ingest_workflows({**EVENT, 'source': 'backfill', 'read': True})
    ensure.assert_not_called()


@pytest.mark.asyncio
async def test_runs_enabled_workflows():
    wf1 = MagicMock(id='w1', compiled_steps={'version': 1, 'steps': []})
    with patch('services.ingest_dispatcher._ensure_engine'), patch(
        'services.ingest_dispatcher.async_session_factory'
    ) as factory:
        session = AsyncMock()
        session.commit = AsyncMock()
        cm = AsyncMock()
        cm.__aenter__.return_value = session
        factory.return_value = cm
        with patch(
            'services.ingest_dispatcher.ensure_system_workflows',
            new=AsyncMock(),
        ), patch(
            'services.ingest_dispatcher.workflows_repo.list_enabled_by_trigger',
            new=AsyncMock(return_value=[wf1]),
        ), patch(
            'services.ingest_dispatcher.execute_workflow',
            new=AsyncMock(),
        ) as execute:
            await dispatch_ingest_workflows(EVENT)
    execute.assert_awaited_once()