from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from repositories.outbox_repo import (
    AGGREGATE_DRAFT,
    EVENT_MAIL_DRAFT_SEND,
    enqueue_outbox_event,
)
from services.outbox_payloads import draft_send_payload


async def enqueue_draft_send(
    session: AsyncSession,
    *,
    user_id: str,
    draft_id: UUID,
    overrides: dict | None,
) -> None:
    await enqueue_outbox_event(
        session,
        aggregate_type=AGGREGATE_DRAFT,
        event_type=EVENT_MAIL_DRAFT_SEND,
        payload=draft_send_payload(
            user_id=user_id,
            draft_id=draft_id,
            overrides=overrides,
        ),
    )


def utcnow() -> datetime:
    return datetime.now(UTC)