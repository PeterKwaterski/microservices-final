from uuid import UUID

from clients.llm.base import LlmProvider
from schemas.context import ProposedFact
from schemas.emails import GeneratedDraftContent, ThreadResponse
from services.fact_filter import filter_proposed_facts


async def generate_draft_for_thread(
    llm: LlmProvider,
    thread: ThreadResponse,
    reply_id: UUID,
    *,
    prompt_block: str = '',
) -> GeneratedDraftContent:
    return await llm.generate_draft(thread, reply_id=reply_id, prompt_block=prompt_block)


async def extract_facts_for_thread(
    llm: LlmProvider,
    thread: ThreadResponse,
    *,
    prompt_block: str = '',
) -> list[ProposedFact]:
    facts = await llm.extract_facts_from_thread(thread, prompt_block=prompt_block)
    return filter_proposed_facts(facts)
