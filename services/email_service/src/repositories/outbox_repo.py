from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import OutboxEvent

EVENT_MAILBOX_CONNECTION_CHANGED = 'mailbox.connection.changed'
EVENT_MAIL_MESSAGE_INGESTED = 'mail.message.ingested'
EVENT_MAIL_MESSAGE_UPDATED = 'mail.message.updated'
EVENT_MAIL_MESSAGE_DELETED = 'mail.message.deleted'
EVENT_MAIL_DRAFT_SEND = 'mail.draft.send'

AGGREGATE_MAILBOX_CONNECTION = 'mailbox_connection'
AGGREGATE_MAIL_MESSAGE = 'mail_message'
AGGREGATE_DRAFT = 'draft'


async def enqueue_outbox_event(
    session: AsyncSession,
    *,
    aggregate_type: str,
    event_type: str,
    payload: dict,
) -> OutboxEvent:
    row = OutboxEvent(
        aggregate_type=aggregate_type,
        event_type=event_type,
        payload=payload,
    )
    session.add(row)
    await session.flush()
    return row


async def fetch_unpublished_batch(
    session: AsyncSession,
    *,
    limit: int = 100,
) -> list[OutboxEvent]:
    stmt = (
        select(OutboxEvent)
        .where(OutboxEvent.published_at.is_(None))
        .order_by(OutboxEvent.created_at.asc())
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def mark_published(session: AsyncSession, event_id: UUID) -> None:
    stmt = (
        update(OutboxEvent)
        .where(OutboxEvent.id == event_id)
        .values(published_at=datetime.now(UTC))
    )
    await session.execute(stmt)
    await session.flush()
