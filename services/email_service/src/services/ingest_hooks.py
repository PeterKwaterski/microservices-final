import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

logger = logging.getLogger(__name__)

IngestSource = Literal['backfill', 'sync', 'webhook']


@dataclass(frozen=True)
class MessageIngestedEvent:
    event_version: int
    user_id: str
    mailbox_email: str
    provider: str
    email_id: UUID
    provider_message_id: str
    occurred_at: datetime
    source: IngestSource


class IngestEventPublisher(Protocol):
    async def message_ingested(self, event: MessageIngestedEvent) -> None:
        pass


class NoOpIngestEventPublisher:
    async def message_ingested(self, event: MessageIngestedEvent) -> None:
        logger.info(
            'ingest_event_stub topic=mail.message.ingested email_id=%s provider_message_id=%s source=%s',
            event.email_id,
            event.provider_message_id,
            event.source,
        )


_publisher: IngestEventPublisher = NoOpIngestEventPublisher()


def get_ingest_event_publisher() -> IngestEventPublisher:
    return _publisher


def set_ingest_event_publisher(publisher: IngestEventPublisher) -> None:
    global _publisher
    _publisher = publisher