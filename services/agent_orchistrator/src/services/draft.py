from uuid import UUID

from clients.llm.base import LlmProvider
from schemas.emails import GeneratedDraftContent, ThreadResponse


async def generate_draft_for_thread(
    llm: LlmProvider,
    thread: ThreadResponse,
    reply_id: UUID,
) -> GeneratedDraftContent:
    return await llm.generate_draft(thread, reply_id=reply_id)