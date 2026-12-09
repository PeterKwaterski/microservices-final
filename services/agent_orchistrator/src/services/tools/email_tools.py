import logging
from typing import Any
from uuid import UUID

from clients import context_client, email_client
from clients.email_client import EmailClientError
from clients.llm.openai_provider import get_llm_provider
from middleware.internal_auth import CallerContext
from schemas.context import ContextQueryResponse, FactSource, ProposedFact
from schemas.emails import EmailDetail, MailCategory
from services.classify import classify_and_extract_email
from services.context_flow import (
    build_query_text_from_email,
    fetch_context_for_thread,
    publish_proposed_facts,
)
from services.draft import extract_facts_for_thread, generate_draft_for_thread
from services.tools.execution_context import ExecutionContext

logger = logging.getLogger(__name__)


async def tool_email_get(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    email_id = UUID(str(inputs.get('email_id') or ctx.event.get('email_id')))
    email = await email_client.get_email(ctx.caller, email_id)
    ctx.cache['email'] = email
    return {
        'email_id': str(email_id),
        'subject': email.summary.subject,
        'from_address': email.summary.from_address,
        'context_query': build_query_text_from_email(email),
        'email': email.model_dump(mode='json'),
    }


async def tool_classify_and_extract(
    ctx: ExecutionContext, inputs: dict[str, Any]
) -> dict[str, Any]:
    email_id = UUID(str(inputs.get('email_id') or ctx.event.get('email_id')))
    prompt_block = str(inputs.get('prompt_block') or '')
    email = ctx.cache.get('email')
    if email is None:
        email = await email_client.get_email(ctx.caller, email_id)
        ctx.cache['email'] = email
    llm = get_llm_provider()
    result = await classify_and_extract_email(
        llm, email, prompt_block=prompt_block
    )
    return {
        'category': result.category,
        'proposed_facts': [f.model_dump(mode='json') for f in result.proposed_facts],
    }


async def tool_publish_facts(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    facts_raw = inputs.get('facts') or []
    facts: list[ProposedFact] = []
    for item in facts_raw:
        if isinstance(item, ProposedFact):
            facts.append(item)
        elif isinstance(item, dict):
            facts.append(ProposedFact.model_validate(item))
    source: FactSource = inputs.get('source') or 'email_ingest'
    source_id = str(inputs.get('source_id') or ctx.event.get('email_id') or 'manual')
    await publish_proposed_facts(
        ctx.caller,
        source=source,
        source_id=source_id,
        facts=facts,
        mailbox_email=ctx.event.get('mailbox_email'),
    )
    return {'published': len(facts)}


async def apply_category_actions(
    caller: CallerContext,
    email_id: UUID,
    category: MailCategory,
    *,
    prompt_block: str = '',
    mailbox_email: str | None = None,
) -> dict[str, Any]:
    logger.info('email classified email_id=%s category=%s', email_id, category)
    if category == 'needs_attention':
        # Stays in the inbox; email-api records the decision so the UI can show it.
        await email_client.move_email(caller, email_id, 'needs_attention')
        return {'action': 'none', 'category': category}
    if category == 'junk':
        await email_client.move_email(caller, email_id, 'junk')
        return {'action': 'moved', 'category': category, 'folder': 'junk'}
    thread = await email_client.get_thread_by_email_id(caller, email_id)
    if not thread.messages:
        raise EmailClientError('thread empty', 404)
    reply_id = thread.messages[-1].summary.email_id
    llm = get_llm_provider()
    context = await fetch_context_for_thread(caller, thread)
    block = prompt_block or context.prompt_block
    content = await generate_draft_for_thread(llm, thread, reply_id, prompt_block=block)
    await email_client.store_draft(caller, thread.thread_id, content)
    await email_client.move_email(caller, email_id, 'draft_ready')
    facts = await extract_facts_for_thread(llm, thread, prompt_block=block)
    await publish_proposed_facts(
        caller,
        source='draft_generation',
        source_id=str(thread.thread_id),
        facts=facts,
        mailbox_email=mailbox_email,
    )
    return {'action': 'draft_ready', 'category': category, 'thread_id': str(thread.thread_id)}


async def tool_apply_category(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    email_id = UUID(str(inputs.get('email_id') or ctx.event.get('email_id')))
    category = str(inputs.get('category'))
    if category not in {'junk', 'needs_attention', 'draft_ready'}:
        raise ValueError(f'invalid category {category}')
    prompt_block = str(inputs.get('prompt_block') or '')
    return await apply_category_actions(
        ctx.caller,
        email_id,
        category,  # type: ignore[arg-type]
        prompt_block=prompt_block,
        mailbox_email=ctx.event.get('mailbox_email'),
    )


async def tool_list_summaries(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    page = int(inputs.get('page') or 1)
    page_size = int(inputs.get('page_size') or 20)
    folder_semantic = inputs.get('folder_semantic')
    mailbox_email = inputs.get('mailbox_email')
    result = await email_client.list_emails(
        ctx.caller,
        page=page,
        page_size=page_size,
        folder_semantic=folder_semantic,
        mailbox_email=mailbox_email,
    )
    return result.model_dump(mode='json')


async def tool_aggregate_stats(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    semiotics = ['review', 'needs_attention', 'inbox', 'junk']
    counts: dict[str, int] = {}
    for semantic in semiotics:
        resp = await email_client.list_emails(
            ctx.caller,
            page=1,
            page_size=1,
            folder_semantic=semantic,
        )
        counts[semantic] = resp.total
    return {
        'mailbox_email': ctx.event.get('mailbox_email') or ctx.caller.email,
        'counts': counts,
        'generated_for_user': ctx.caller.user_id,
    }


async def tool_context_query(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    query_text = str(inputs.get('query_text') or '')
    limit = int(inputs.get('limit') or 8)
    if not query_text and ctx.cache.get('email'):
        email: EmailDetail = ctx.cache['email']
        query_text = build_query_text_from_email(email)
    if not query_text:
        query_text = 'user work context'
    try:
        response = await context_client.query_context(
            ctx.caller, query_text, limit=limit
        )
    except context_client.ContextClientError:
        response = ContextQueryResponse()
    return {
        'prompt_block': response.prompt_block,
        'items': [item.model_dump(mode='json') for item in response.items],
    }
