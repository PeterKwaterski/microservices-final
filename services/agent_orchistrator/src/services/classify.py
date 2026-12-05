from clients.llm.base import LlmProvider
from schemas.emails import ClassificationResult, EmailDetail


async def classify_email(llm: LlmProvider, email: EmailDetail) -> ClassificationResult:
    return await llm.classify(email)