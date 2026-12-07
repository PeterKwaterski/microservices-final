from typing import Any
from uuid import UUID

from clients.llm.openai_provider import get_llm_provider
from clients import teams_client
from middleware.internal_auth import CallerContext
from schemas.context import ProposedFact
from services.context_flow import publish_proposed_facts
from services.tools.execution_context import ExecutionContext


async def tool_teams_get(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    mid = UUID(str(inputs.get('message_id') or ctx.event.get('message_id')))
    msg = await teams_client.get_message(ctx.caller, mid)
    ctx.cache['teams_message'] = msg
    return msg.model_dump()


async def tool_teams_classify(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    msg = ctx.cache.get('teams_message')
    if msg is None:
        await tool_teams_get(ctx, inputs)
        msg = ctx.cache['teams_message']
    llm = get_llm_provider()
    prompt_block = str(inputs.get('prompt_block') or '')
    category = await llm.classify_teams_message(msg, prompt_block=prompt_block)
    return {'category': category, 'proposed_facts': []}


async def tool_teams_apply_status(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    mid = UUID(str(inputs.get('message_id') or ctx.event.get('message_id')))
    category = str(inputs.get('category') or 'none')
    if category == 'ignore':
        return {'action': 'none'}
    status = 'needs_attention' if category == 'needs_attention' else 'draft_ready'
    if category == 'needs_attention':
        await teams_client.set_agent_status(ctx.caller, mid, 'needs_attention')
        return {'action': 'flagged', 'status': status}
    if category == 'draft_ready':
        await teams_client.set_agent_status(ctx.caller, mid, 'draft_ready')
        draft = await _generate_teams_draft(ctx.caller, ctx.cache.get('teams_message'))
        return {'action': 'draft_ready', 'draft': draft}
    return {'action': 'none'}


async def _generate_teams_draft(caller: CallerContext, msg) -> str:
    llm = get_llm_provider()
    return await llm.generate_teams_reply(msg.body_text if msg else '')


async def tool_teams_aggregate_stats(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    stats = await teams_client.aggregate_stats(ctx.caller)
    return {'teams': stats}