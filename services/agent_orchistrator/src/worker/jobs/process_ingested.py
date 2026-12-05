import logging
from uuid import UUID

from clients import email_client
from clients.email_client import EmailClientError
from clients.llm.openai_provider import get_llm_provider
from middleware.internal_auth import CallerContext
from schemas.emails import AgentFailureUpsertRequest, IngestedEventPayload, MailCategory
from services.classify import classify_and_extract_email
from services.context_flow import (
    fetch_context_for_email,
    fetch_context_for_thread,
    publish_proposed_facts,
)
from services.draft import extract_facts_for_thread, generate_draft_for_thread

logger = logging.getLogger(__name__)


def caller_from_payload(payload: IngestedEventPayload) -> CallerContext:
    return CallerContext(
        user_id=payload.user_id,
        email=payload.mailbox_email,
        authorization=None,
    )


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
    except EmailClientError:
        logger.exception('failed to record agent failure email_id=%s', email_id)


async def apply_category_actions(
    caller: CallerContext,
    email_id: UUID,
    category: MailCategory,
    *,
    event_payload: dict,
    mailbox_email: str | None,
) -> None:
    if category == 'needs_attention':
        return
    if category == 'junk':
        await email_client.move_email(caller, email_id, 'junk')
        return
    thread = await email_client.get_thread_by_email_id(caller, email_id)
    if not thread.messages:
        raise EmailClientError('thread empty', 404)
    reply_id = thread.messages[-1].summary.email_id
    llm = get_llm_provider()
    context = await fetch_context_for_thread(caller, thread)
    content = await generate_draft_for_thread(
        llm, thread, reply_id, prompt_block=context.prompt_block
    )
    await email_client.store_draft(caller, thread.thread_id, content)
    await email_client.move_email(caller, email_id, 'draft_ready')
    facts = await extract_facts_for_thread(
        llm, thread, prompt_block=context.prompt_block
    )
    await publish_proposed_facts(
        caller,
        source='draft_generation',
        source_id=str(thread.thread_id),
        facts=facts,
        mailbox_email=mailbox_email,
    )


async def process_ingested_event(raw: dict) -> None:
    payload = IngestedEventPayload.model_validate(raw)
    if payload.source == 'backfill' and payload.read is True:
        return

    caller = caller_from_payload(payload)
    email_id = UUID(payload.email_id)
    event_dict = raw

    try:
        email = await email_client.get_email(caller, email_id)
        llm = get_llm_provider()
        context = await fetch_context_for_email(caller, email)
        result = await classify_and_extract_email(
            llm, email, prompt_block=context.prompt_block
        )
        await publish_proposed_facts(
            caller,
            source='email_ingest',
            source_id=str(email_id),
            facts=result.proposed_facts,
            mailbox_email=payload.mailbox_email,
        )
        await apply_category_actions(
            caller,
            email_id,
            result.category,
            event_payload=event_dict,
            mailbox_email=payload.mailbox_email,
        )
    except Exception as e:
        logger.exception('ingested pipeline failed email_id=%s', email_id)
        await record_pipeline_failure(
            caller,
            email_id,
            payload.mailbox_email,
            event_dict,
            str(e),
        )