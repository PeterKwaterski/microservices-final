from sqlalchemy.ext.asyncio import AsyncSession

from config import CONTEXT_SIMILARITY_MAX_DISTANCE, PROMPT_BLOCK_MAX_CHARS
from repositories import facts_repo
from schemas.context import ContextQueryItem, ContextQueryResponse
from services.embeddings import get_embedding_service


def build_prompt_block(items: list[ContextQueryItem]) -> str:
    if not items:
        return ''
    lines = ['Long-term context about people, preferences, and standing facts:']
    budget = PROMPT_BLOCK_MAX_CHARS
    for item in items:
        entity_part = f' ({item.entity})' if item.entity else ''
        line = f'- [{item.fact_type}]{entity_part}: {item.summary}'
        if len(line) + 1 > budget:
            break
        lines.append(line)
        budget -= len(line) + 1
    return '\n'.join(lines)


async def query_context(
    session: AsyncSession,
    *,
    user_id: str,
    query_text: str,
    limit: int,
    fact_types: list[str] | None,
) -> ContextQueryResponse:
    if not query_text.strip():
        return ContextQueryResponse()

    embedder = get_embedding_service()
    embedding = await embedder.embed(query_text)
    rows = await facts_repo.search_similar_facts(
        session,
        user_id=user_id,
        embedding=embedding,
        limit=limit,
        max_distance=CONTEXT_SIMILARITY_MAX_DISTANCE,
        fact_types=fact_types,
    )
    items = [
        ContextQueryItem(
            id=fact.id,
            fact_type=fact.fact_type,
            summary=fact.summary,
            entity=fact.entity,
            score=1.0 - dist,
        )
        for fact, dist in rows
    ]
    prompt_block = build_prompt_block(items)
    return ContextQueryResponse(items=items, prompt_block=prompt_block)
