from unittest.mock import AsyncMock, patch

import pytest

from middleware.internal_auth import CallerContext
from schemas.context import ProposedFact
from services.context_flow import publish_proposed_facts

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_publish_proposed_facts_skips_empty():
    with patch('services.context_flow.get_producer', new=AsyncMock()) as get_producer:
        await publish_proposed_facts(
            CallerContext(user_id='u1', email=None, authorization=None),
            source='email_ingest',
            source_id='e1',
            facts=[],
        )
    get_producer.assert_not_awaited()


@pytest.mark.asyncio
async def test_publish_proposed_facts_sends_kafka():
    producer = AsyncMock()
    with (
        patch('services.context_flow.get_producer', new=AsyncMock(return_value=producer)),
        patch('services.context_flow.publish_event', new=AsyncMock()) as publish,
    ):
        await publish_proposed_facts(
            CallerContext(user_id='u1', email='m@x.com', authorization=None),
            source='email_ingest',
            source_id='11111111-1111-4111-8111-111111111111',
            facts=[
                ProposedFact(
                    fact_type='preference',
                    summary='Alex prefers Slack over email',
                    entity='Alex',
                    confidence=0.9,
                )
            ],
            mailbox_email='m@x.com',
        )
    publish.assert_awaited_once()
    assert publish.await_args.kwargs['topic'] == 'context.facts.proposed'
    assert publish.await_args.kwargs['key'] == 'u1'
