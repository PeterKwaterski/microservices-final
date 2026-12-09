import logging
from uuid import UUID

from clients import context_client
from clients.llm.openai_provider import get_llm_provider
from middleware.internal_auth import CallerContext
from schemas.context import ProposedFact
from schemas.workflows import MemoryCommandResponse
from services.context_flow import publish_proposed_facts

logger = logging.getLogger(__name__)


async def list_facts(caller: CallerContext, *, page: int, page_size: int) -> dict:
    return await context_client.list_facts(caller, page=page, page_size=page_size)


async def deactivate_fact(caller: CallerContext, fact_id: UUID) -> None:
    await context_client.deactivate_fact(caller, fact_id)


async def apply_memory_command(
    caller: CallerContext, instruction: str
) -> MemoryCommandResponse:
    facts_payload = await context_client.list_facts(caller, page=1, page_size=100)
    items = facts_payload.get('items') or []
    llm = get_llm_provider()
    parsed = await llm.parse_memory_command(
        instruction=instruction,
        facts=items,
    )
    deactivated: list[UUID] = []
    for raw_id in parsed.get('deactivate_ids') or []:
        try:
            fact_id = UUID(str(raw_id))
            await context_client.deactivate_fact(caller, fact_id)
            deactivated.append(fact_id)
        except Exception:
            logger.exception('failed to deactivate fact %s', raw_id)
    proposed: list[ProposedFact] = []
    for item in parsed.get('proposed_facts') or []:
        if isinstance(item, dict) and item.get('summary'):
            try:
                proposed.append(ProposedFact.model_validate(item))
            except Exception:
                continue
    if proposed:
        await publish_proposed_facts(
            caller,
            source='user_memory',
            source_id='memory-command',
            facts=proposed,
            mailbox_email=caller.email,
        )
    return MemoryCommandResponse(
        deactivated_ids=deactivated,
        proposed_count=len(proposed),
        message=str(parsed.get('message') or 'Memory updated'),
    )
