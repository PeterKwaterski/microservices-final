from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from providers.types import IngestedMessage
from repositories.emails_repo import upsert_ingested_message
from repositories.outbox_repo import (
    AGGREGATE_MAIL_MESSAGE,
    EVENT_MAIL_MESSAGE_INGESTED,
    enqueue_outbox_event,
)
from services.ingest_hooks import IngestSource
from services.outbox_payloads import message_ingested_payload


async def apply_ingested_message(
    session: AsyncSession,
    *,
    user_id: str,
    mailbox_email: str,
    provider: str,
    message: IngestedMessage,
    source: IngestSource,
) -> bool:
    result = await upsert_ingested_message(session, user_id, mailbox_email, message)
    if not result.inserted:
        return False
    occurred_at = datetime.now(UTC)
    await enqueue_outbox_event(
        session,
        aggregate_type=AGGREGATE_MAIL_MESSAGE,
        event_type=EVENT_MAIL_MESSAGE_INGESTED,
        payload=message_ingested_payload(
            user_id=user_id,
            mailbox_email=mailbox_email,
            provider=provider,
            email_id=result.email_id,
            provider_message_id=message.provider_message_id,
            occurred_at=occurred_at,
            source=source,
        ),
    )
    return True