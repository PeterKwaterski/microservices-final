from typing import Protocol

from schemas.emails import ClassificationResult, EmailDetail, GeneratedDraftContent, ThreadResponse


class LlmProvider(Protocol):
    async def classify(self, email: EmailDetail) -> ClassificationResult:
        pass

    async def generate_draft(
        self,
        thread: ThreadResponse,
        *,
        reply_id,
    ) -> GeneratedDraftContent:
        pass