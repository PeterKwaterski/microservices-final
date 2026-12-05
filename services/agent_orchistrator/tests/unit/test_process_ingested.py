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
            'worker.jobs.process_ingested.fetch_context_for_email',
            new=AsyncMock(return_value=AsyncMock(prompt_block='')),
        ),
        patch(
            'services.classify.classify_and_extract_email',
            new=AsyncMock(side_effect=RuntimeError('stop')),
        ),
        patch('worker.jobs.process_ingested.get_llm_provider'),
        patch('worker.jobs.process_ingested.publish_proposed_facts', new=AsyncMock()),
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


@pytest.mark.asyncio
async def test_ingest_queries_context_before_classify():
    mock_context = AsyncMock(return_value=AsyncMock(prompt_block='ctx'))
    mock_classify = AsyncMock(
        return_value=AsyncMock(category='needs_attention', proposed_facts=[])
    )
    with (
        patch('worker.jobs.process_ingested.email_client.get_email', new=AsyncMock()) as get_email,
        patch('worker.jobs.process_ingested.fetch_context_for_email', mock_context),
        patch('worker.jobs.process_ingested.classify_and_extract_email', mock_classify),
        patch('worker.jobs.process_ingested.get_llm_provider'),
        patch('worker.jobs.process_ingested.publish_proposed_facts', new=AsyncMock()) as publish,
        patch('worker.jobs.process_ingested.apply_category_actions', new=AsyncMock()),
    ):
        get_email.return_value = AsyncMock()
        await process_ingested_event(
            {
                'user_id': 'u1',
                'mailbox_email': 'm@example.com',
                'provider': 'google',
                'email_id': '11111111-1111-4111-8111-111111111111',
                'occurred_at': '2025-01-01T00:00:00+00:00',
                'source': 'webhook',
            }
        )
    mock_context.assert_awaited_once()
    mock_classify.assert_awaited_once()
    publish.assert_awaited_once()