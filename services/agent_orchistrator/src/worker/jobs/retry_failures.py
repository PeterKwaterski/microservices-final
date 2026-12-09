import logging

from clients import email_client
from clients.email_client import EmailClientError
from schemas.emails import AgentFailureResponse
from worker.jobs.process_ingested import process_ingested_event

logger = logging.getLogger(__name__)


async def retry_single_failure(item: AgentFailureResponse) -> None:
    failure_id = item.id
    user_id = item.user_id
    email_id = item.email_id
    mailbox_email = item.mailbox_email
    payload = item.payload

    try:
        if payload.get('email_id'):
            await process_ingested_event(payload)
        else:
            await process_ingested_event(
                {
                    'user_id': user_id,
                    'mailbox_email': mailbox_email or '',
                    'email_id': str(email_id),
                    'provider': '',
                    'occurred_at': '',
                    'source': 'webhook',
                }
            )
        await email_client.resolve_failure(failure_id)
    except Exception:
        logger.exception('retry failed failure_id=%s', failure_id)


async def run_failure_retry_sweep(limit: int = 50) -> None:
    try:
        pending = await email_client.list_pending_failures(limit=limit)
    except EmailClientError:
        logger.exception('list pending failures failed')
        return
    for item in pending.items:
        await retry_single_failure(item)
