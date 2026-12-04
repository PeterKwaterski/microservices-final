from datetime import datetime
from uuid import UUID

from services.ingest_hooks import IngestSource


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
    provider_message_id: str,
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

def kafka_partition_key(payload: dict) -> str:
    return str(payload.get('user_id') or payload.get('mailbox_email') or '')