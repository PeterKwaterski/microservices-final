from typing import Protocol

from schemas.context import ProposedFact
from schemas.emails import (
    ClassifyAndExtractResult,
    EmailDetail,
    GeneratedDraftContent,
    ThreadResponse,
)


class LlmProvider(Protocol):
    async def classify_and_extract(
        self,
        email: EmailDetail,
        *,
        prompt_block: str = '',
    ) -> ClassifyAndExtractResult:
        pass

    async def extract_facts_from_thread(
        self,
        thread: ThreadResponse,
        *,
        prompt_block: str = '',
    ) -> list[ProposedFact]:
        pass

    async def generate_draft(
        self,
        thread: ThreadResponse,
        *,
        reply_id,
        prompt_block: str = '',
    ) -> GeneratedDraftContent:
        pass
