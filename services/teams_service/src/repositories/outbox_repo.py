import json
from datetime import UTC, datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

EVENT_TEAMS_MESSAGE_INGESTED = 'teams.message.ingested'


async def enqueue_ingested(
    session: AsyncSession,
    *,
    user_id: str,
    account_key: str,
    chat_id: str,
    message_id: str,
    provider_message_id: str,
) -> None:
    payload = {
        'event_version': 1,
        'user_id': user_id,
        'account_key': account_key,
        'chat_id': chat_id,
        'message_id': message_id,
        'provider_message_id': provider_message_id,
        'occurred_at': datetime.now(UTC).isoformat(),
        'source': 'sync',
    }
    await session.execute(
        text(
            'INSERT INTO teams_outbox (aggregate_type, event_type, payload) VALUES (:agg, :etype, CAST(:payload AS jsonb))'
        ),
        {
            'agg': 'teams_message',
            'etype': EVENT_TEAMS_MESSAGE_INGESTED,
            'payload': json.dumps(payload),
        },
    )


async def fetch_pending(session: AsyncSession, limit: int = 20) -> list[dict]:
    result = await session.execute(
        text(
            'SELECT id, event_type, payload FROM teams_outbox WHERE published_at IS NULL ORDER BY id LIMIT :lim'
        ),
        {'lim': limit},
    )
    return [dict(r) for r in result.mappings().all()]


async def mark_published(session: AsyncSession, row_id: int) -> None:
    await session.execute(
        text('UPDATE teams_outbox SET published_at = now() WHERE id = :id'),
        {'id': row_id},
    )
