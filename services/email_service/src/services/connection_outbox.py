from sqlalchemy.ext.asyncio import AsyncSession

from repositories.outbox_repo import (
    AGGREGATE_MAILBOX_CONNECTION,
    EVENT_MAILBOX_CONNECTION_CHANGED,
    enqueue_outbox_event,
)
from services.outbox_payloads import connection_changed_payload

async def enqueue_connection_changed(
    session: AsyncSession,
    *,
    user_id: str,
    mailbox_email: str,
    provider: str,
    event: str = 'linked',
) -> None:
    await enqueue_outbox_event(
        session,
        aggregate_type=AGGREGATE_MAILBOX_CONNECTION,
        event_type=EVENT_MAILBOX_CONNECTION_CHANGED,
        payload=connection_changed_payload(
            user_id=user_id,
            mailbox_email=mailbox_email,
            provider=provider,
            event=event,
        ),
    )
