from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from providers.types import IngestedMessage
from repositories.emails_repo import soft_delete_message, upsert_ingested_message
from repositories.outbox_repo import (
    AGGREGATE_MAIL_MESSAGE,
    EVENT_MAIL_MESSAGE_DELETED,
    EVENT_MAIL_MESSAGE_INGESTED,
    EVENT_MAIL_MESSAGE_UPDATED,
    enqueue_outbox_event,
)
from services.ingest_types import IngestSource
from services.outbox_payloads import (
    message_deleted_payload,
    message_ingested_payload,
    message_updated_payload,
)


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
    if result.change == 'unchanged':
        return False

    occurred_at = datetime.now(UTC)
    provider_message_id = message.provider_message_id or ''
    if result.change == 'inserted':
        await enqueue_outbox_event(
            session,
            aggregate_type=AGGREGATE_MAIL_MESSAGE,
            event_type=EVENT_MAIL_MESSAGE_INGESTED,
            payload=message_ingested_payload(
                user_id=user_id,
                mailbox_email=mailbox_email,
                provider=provider,
                email_id=result.email_id,
                provider_message_id=provider_message_id,
                occurred_at=occurred_at,
                source=source,
                read=message.read,
            ),
        )
    else:
        await enqueue_outbox_event(
            session,
            aggregate_type=AGGREGATE_MAIL_MESSAGE,
            event_type=EVENT_MAIL_MESSAGE_UPDATED,
            payload=message_updated_payload(
                user_id=user_id,
                mailbox_email=mailbox_email,
                provider=provider,
                email_id=result.email_id,
                provider_message_id=provider_message_id,
                occurred_at=occurred_at,
                source=source,
            ),
        )
    return True


async def apply_deleted_message(
    session: AsyncSession,
    *,
    user_id: str,
    mailbox_email: str,
    provider: str,
    provider_message_id: str,
    source: IngestSource,
) -> bool:
    result = await soft_delete_message(
        session, user_id, mailbox_email, provider_message_id
    )
    if not result.deleted or result.email_id is None:
        return False

    occurred_at = datetime.now(UTC)
    await enqueue_outbox_event(
        session,
        aggregate_type=AGGREGATE_MAIL_MESSAGE,
        event_type=EVENT_MAIL_MESSAGE_DELETED,
        payload=message_deleted_payload(
            user_id=user_id,
            mailbox_email=mailbox_email,
            provider=provider,
            email_id=result.email_id,
            provider_message_id=provider_message_id,
            occurred_at=occurred_at,
            source=source,
        ),
    )
    return True
