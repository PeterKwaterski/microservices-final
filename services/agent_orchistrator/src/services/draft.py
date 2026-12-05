from uuid import UUID

from clients.llm.base import LlmProvider
from schemas.emails import GeneratedDraftContent, ThreadResponse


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
):
    return await llm.extract_facts_from_thread(thread, prompt_block=prompt_block)