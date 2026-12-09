import uuid
from unittest.mock import AsyncMock, patch

import pytest

from schemas.context import MergeDecision, ProposedFact
from services.merge import dedupe_key, ingest_proposed_fact

pytestmark = pytest.mark.unit


def test_dedupe_key_stable():
    a = dedupe_key('email_ingest', 'id1', 'Hello   world')
    b = dedupe_key('email_ingest', 'id1', 'hello world')
    assert a == b


@pytest.mark.asyncio
async def test_ingest_skips_when_dedup_exists():
    session = AsyncMock()
    fact_id = uuid.uuid4()
    dedup_row = type('Dedup', (), {'fact_id': fact_id})()
    with patch('services.merge.facts_repo.get_dedup', new=AsyncMock(return_value=dedup_row)):
        result = await ingest_proposed_fact(
            session,
            user_id='u1',
            source='email_ingest',
            source_id='e1',
            proposal=ProposedFact(
                fact_type='preference',
                summary='Prefers morning meetings',
                confidence=0.8,
            ),
        )
    assert result == fact_id


@pytest.mark.asyncio
async def test_ingest_ignore_records_dedup():
    session = AsyncMock()
    proposal = ProposedFact(
        fact_type='other',
        summary='Noise',
        confidence=0.9,
    )
    with (
        patch('services.merge.facts_repo.get_dedup', new=AsyncMock(return_value=None)),
        patch('services.merge.get_embedding_service') as embed_svc,
        patch('services.merge.facts_repo.search_similar_facts', new=AsyncMock(return_value=[])),
        patch('services.merge.get_merge_service') as merge_svc,
    ):
        embed_svc.return_value.embed = AsyncMock(return_value=[0.1] * 1536)
        merge_svc.return_value.decide_merge = AsyncMock(
            return_value=MergeDecision(
                action='ignore',
                fact_type='other',
                summary='Noise',
            )
        )
        with patch('services.merge.facts_repo.record_dedup', new=AsyncMock()) as record:
            result = await ingest_proposed_fact(
                session,
                user_id='u1',
                source='email_ingest',
                source_id='e1',
                proposal=proposal,
            )
    assert result is None
    record.assert_awaited_once()
