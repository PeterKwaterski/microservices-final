import logging
from uuid import UUID

from clients import email_client
from middleware.internal_auth import CallerContext
from schemas.emails import AgentFailureUpsertRequest

logger = logging.getLogger(__name__)


async def record_pipeline_failure(
    caller: CallerContext,
    email_id: UUID,
    mailbox_email: str | None,
    payload: dict,
    error: str,
    action: str = 'pipeline',
) -> None:
    try:
        await email_client.record_failure(
            caller,
            AgentFailureUpsertRequest(
                email_id=email_id,
                mailbox_email=mailbox_email,
                action=action,
                payload=payload,
                error=error,
            ),
        )
    except Exception:  # never let failure bookkeeping crash the Kafka consumer
        logger.exception('failed to record agent failure email_id=%s', email_id)
