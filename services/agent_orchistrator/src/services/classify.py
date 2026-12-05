from clients.llm.base import LlmProvider
from schemas.emails import ClassifyAndExtractResult, EmailDetail


async def classify_and_extract_email(
    llm: LlmProvider,
    email: EmailDetail,
    *,
    prompt_block: str = '',
) -> ClassifyAndExtractResult:
    return await llm.classify_and_extract(email, prompt_block=prompt_block)