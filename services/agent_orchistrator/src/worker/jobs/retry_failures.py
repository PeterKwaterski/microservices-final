import logging
from uuid import UUID

from clients import email_client
from clients.email_client import EmailClientError
from middleware.internal_auth import CallerContext
from schemas.emails import AgentFailureResponse
from worker.jobs.process_ingested import apply_category_actions, process_ingested_event

logger = logging.getLogger(__name__)


async def retry_single_failure(item: AgentFailureResponse) -> None:
    failure_id = item.id
    user_id = item.user_id
    email_id = item.email_id
    mailbox_email = item.mailbox_email
    action = item.action
    payload = item.payload

    caller = CallerContext(user_id=user_id, email=mailbox_email, authorization=None)

    try:
        if action == 'pipeline' and payload.get('email_id'):
            await process_ingested_event(payload)
        elif action == 'pipeline':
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
        else:
            email = await email_client.get_email(caller, email_id)
            from clients.llm.openai_provider import get_llm_provider
            from services.classify import classify_email

            classification = await classify_email(get_llm_provider(), email)
            await apply_category_actions(
                caller,
                email_id,
                classification.category,
                event_payload=payload,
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