from clients.llm.base import LlmProvider
from schemas.emails import ClassifyAndExtractResult, EmailDetail
from services.classify_heuristics import apply_reply_request_heuristics
from services.fact_filter import filter_proposed_facts


async def classify_and_extract_email(
    llm: LlmProvider,
    email: EmailDetail,
    *,
    prompt_block: str = '',
) -> ClassifyAndExtractResult:
    result = await llm.classify_and_extract(email, prompt_block=prompt_block)
    result = apply_reply_request_heuristics(email, result)
    filtered = filter_proposed_facts(result.proposed_facts)
    return ClassifyAndExtractResult(category=result.category, proposed_facts=filtered)
