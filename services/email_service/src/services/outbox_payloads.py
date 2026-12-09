from datetime import datetime
from uuid import UUID

from config import (
    KAFKA_TOPIC_CONNECTION_CHANGED,
    KAFKA_TOPIC_DRAFT_SEND,
    KAFKA_TOPIC_MESSAGE_DELETED,
    KAFKA_TOPIC_MESSAGE_INGESTED,
    KAFKA_TOPIC_MESSAGE_UPDATED,
)
from repositories.outbox_repo import (
    EVENT_MAIL_DRAFT_SEND,
    EVENT_MAIL_MESSAGE_DELETED,
    EVENT_MAIL_MESSAGE_INGESTED,
    EVENT_MAIL_MESSAGE_UPDATED,
    EVENT_MAILBOX_CONNECTION_CHANGED,
)
from services.ingest_types import IngestSource


def connection_changed_payload(
    *,
    user_id: str,
    mailbox_email: str,
    provider: str,
    event: str = 'linked',
) -> dict:
    return {
        'event_version': 1,
        'event': event,
        'user_id': user_id,
        'mailbox_email': mailbox_email,
        'provider': provider,
    }

def message_ingested_payload(
    *,
    user_id: str,
    mailbox_email: str,
    provider: str,
    email_id: UUID,
    provider_message_id: str | None,
    occurred_at: datetime,
    source: IngestSource,
    read: bool,
) -> dict:
    return {
        'event_version': 1,
        'user_id': user_id,
        'mailbox_email': mailbox_email,
        'provider': provider,
        'email_id': str(email_id),
        'provider_message_id': provider_message_id,
        'occurred_at': occurred_at.isoformat(),
        'source': source,
        'read': read,
    }


def message_updated_payload(
    *,
    user_id: str,
    mailbox_email: str,
    provider: str,
    email_id: UUID,
    provider_message_id: str | None,
    occurred_at: datetime,
    source: IngestSource,
) -> dict:
    return {
        'event_version': 1,
        'user_id': user_id,
        'mailbox_email': mailbox_email,
        'provider': provider,
        'email_id': str(email_id),
        'provider_message_id': provider_message_id,
        'occurred_at': occurred_at.isoformat(),
        'source': source,
    }


def message_deleted_payload(
    *,
    user_id: str,
    mailbox_email: str,
    provider: str,
    email_id: UUID,
    provider_message_id: str | None,
    occurred_at: datetime,
    source: IngestSource,
) -> dict:
    return {
        'event_version': 1,
        'user_id': user_id,
        'mailbox_email': mailbox_email,
        'provider': provider,
        'email_id': str(email_id),
        'provider_message_id': provider_message_id,
        'occurred_at': occurred_at.isoformat(),
        'source': source,
    }


def draft_send_payload(
    *,
    user_id: str,
    draft_id: UUID,
    overrides: dict | None,
) -> dict:
    return {
        'event_version': 1,
        'user_id': user_id,
        'draft_id': str(draft_id),
        'overrides': overrides,
    }

def kafka_partition_key(payload: dict) -> str:
    return str(payload.get('user_id') or payload.get('mailbox_email') or '')


EVENT_TYPE_TO_TOPIC: dict[str, str] = {
    EVENT_MAILBOX_CONNECTION_CHANGED: KAFKA_TOPIC_CONNECTION_CHANGED,
    EVENT_MAIL_MESSAGE_INGESTED: KAFKA_TOPIC_MESSAGE_INGESTED,
    EVENT_MAIL_MESSAGE_UPDATED: KAFKA_TOPIC_MESSAGE_UPDATED,
    EVENT_MAIL_MESSAGE_DELETED: KAFKA_TOPIC_MESSAGE_DELETED,
    EVENT_MAIL_DRAFT_SEND: KAFKA_TOPIC_DRAFT_SEND,
}


def kafka_topic_for_event_type(event_type: str) -> str:
    return EVENT_TYPE_TO_TOPIC.get(event_type, event_type)
