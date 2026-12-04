from unittest.mock import AsyncMock, patch

import pytest

from worker.jobs.connection_handler import handle_connection_changed

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_handle_connection_linked_runs_backfill_register_and_catch_up():
    with (
        patch('worker.jobs.connection_handler.run_backfill_for_mailbox', new=AsyncMock()) as backfill,
        patch('worker.jobs.connection_handler.register_live_sync_for_mailbox', new=AsyncMock()) as register,
        patch('worker.jobs.connection_handler.run_catch_up_for_mailbox', new=AsyncMock()) as catch_up,
        patch('worker.jobs.connection_handler.teardown_mailbox', new=AsyncMock()) as teardown,
    ):
        await handle_connection_changed(
            {'user_id': 'u1', 'mailbox_email': 'a@b.com', 'event': 'linked'}
        )

    backfill.assert_awaited_once()
    register.assert_awaited_once()
    catch_up.assert_awaited_once()
    teardown.assert_not_awaited()


@pytest.mark.asyncio
async def test_handle_connection_unlinked_runs_teardown_only():
    with (
        patch('worker.jobs.connection_handler.run_backfill_for_mailbox', new=AsyncMock()) as backfill,
        patch('worker.jobs.connection_handler.register_live_sync_for_mailbox', new=AsyncMock()) as register,
        patch('worker.jobs.connection_handler.run_catch_up_for_mailbox', new=AsyncMock()) as catch_up,
        patch('worker.jobs.connection_handler.teardown_mailbox', new=AsyncMock()) as teardown,
    ):
        await handle_connection_changed(
            {'user_id': 'u1', 'mailbox_email': 'a@b.com', 'event': 'unlinked'}
        )

    teardown.assert_awaited_once()
    backfill.assert_not_awaited()
    register.assert_not_awaited()
    catch_up.assert_not_awaited()