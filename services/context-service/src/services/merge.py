import json
import logging
import uuid

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession

from config import CONTEXT_MERGE_MAX_DISTANCE, OPENAI_API_KEY, OPENAI_MERGE_MODEL
from db.models import ContextFact
from repositories import facts_repo
from schemas.context import MergeDecision, ProposedFact
from services.embeddings import get_embedding_service

logger = logging.getLogger(__name__)

MERGE_PROMPT = """You reconcile a newly proposed long-term fact with similar existing facts for the same user.
Decide one action:
- insert: the proposal is new and should be stored as-is
- supersede: the proposal updates/replaces one existing fact (set supersede_fact_id to that fact's id)
- ignore: duplicate, noise, or not worth storing

Respond with JSON only:
{"action":"insert"|"supersede"|"ignore","fact_type":"...","summary":"...","entity":null or "name","supersede_fact_id":null or "uuid"}
summary must be self-contained text suitable for future retrieval."""


class MergeService:
    def __init__(self) -> None:
        if not OPENAI_API_KEY:
            raise ValueError('OPENAI_API_KEY is not configured')
        self._client = AsyncOpenAI(api_key=OPENAI_API_KEY)

    async def decide_merge(
        self,
        proposal: ProposedFact,
        candidates: list[tuple[ContextFact, float]],
    ) -> MergeDecision:
        candidate_lines = []
        for fact, dist in candidates:
            candidate_lines.append(
                f'id={fact.id} distance={dist:.4f} type={fact.fact_type} '
                f'entity={fact.entity or ""} summary={fact.summary}'
            )
        user_content = (
            f'New proposal:\n'
            f'type={proposal.fact_type} entity={proposal.entity or ""} '
            f'summary={proposal.summary} evidence={proposal.evidence or ""}\n\n'
            f'Existing candidates:\n' + '\n'.join(candidate_lines)
        )
        response = await self._client.chat.completions.create(
            model=OPENAI_MERGE_MODEL,
            messages=[
                {'role': 'system', 'content': MERGE_PROMPT},
                {'role': 'user', 'content': user_content},
            ],
            response_format={'type': 'json_object'},
            temperature=0,
        )
        text = response.choices[0].message.content or '{}'
        data = json.loads(text)
        action = data.get('action', 'insert')
        if action not in {'insert', 'supersede', 'ignore'}:
            action = 'insert'
        supersede_raw = data.get('supersede_fact_id')
        supersede_id: uuid.UUID | None = None
        if supersede_raw:
            try:
                supersede_id = uuid.UUID(str(supersede_raw))
            except ValueError:
                supersede_id = None
        return MergeDecision(
            action=action,
            fact_type=data.get('fact_type') or proposal.fact_type,
            summary=data.get('summary') or proposal.summary,
            entity=data.get('entity') if data.get('entity') is not None else proposal.entity,
            supersede_fact_id=supersede_id,
        )


_merge_service: MergeService | None = None


def get_merge_service() -> MergeService:
    global _merge_service
    if _merge_service is None:
        _merge_service = MergeService()
    return _merge_service


def dedupe_key(source: str, source_id: str, summary: str) -> str:
    normalized = ' '.join(summary.split()).lower()
    return f'{source}:{source_id}:{hash(normalized)}'


async def ingest_proposed_fact(
    session: AsyncSession,
    *,
    user_id: str,
    source: str,
    source_id: str,
    proposal: ProposedFact,
) -> uuid.UUID | None:
    key = dedupe_key(source, source_id, proposal.summary)
    existing = await facts_repo.get_dedup(session, user_id=user_id, dedupe_key=key)
    if existing is not None:
        return existing.fact_id

    embedder = get_embedding_service()
    embedding = await embedder.embed(proposal.summary)

    candidates = await facts_repo.search_similar_facts(
        session,
        user_id=user_id,
        embedding=embedding,
        limit=5,
        max_distance=CONTEXT_MERGE_MAX_DISTANCE,
    )

    decision: MergeDecision
    if candidates:
        try:
            decision = await get_merge_service().decide_merge(proposal, candidates)
        except Exception:
            logger.exception('merge LLM failed; defaulting to insert')
            decision = MergeDecision(
                action='insert',
                fact_type=proposal.fact_type,
                summary=proposal.summary,
                entity=proposal.entity,
            )
    else:
        decision = MergeDecision(
            action='insert',
            fact_type=proposal.fact_type,
            summary=proposal.summary,
            entity=proposal.entity,
        )

    if decision.action == 'ignore':
        ignored_id = uuid.UUID('00000000-0000-0000-0000-000000000000')
        await facts_repo.record_dedup(session, user_id=user_id, dedupe_key=key, fact_id=ignored_id)
        return None

    final_embedding = embedding
    if decision.summary != proposal.summary:
        final_embedding = await embedder.embed(decision.summary)

    metadata = dict(proposal.metadata)
    if proposal.evidence:
        metadata['evidence'] = proposal.evidence
    metadata['confidence'] = proposal.confidence

    row = await facts_repo.insert_fact(
        session,
        user_id=user_id,
        fact_type=decision.fact_type,
        entity=decision.entity,
        summary=decision.summary,
        embedding=final_embedding,
        metadata=metadata,
        source=source,
        source_id=source_id,
    )

    if decision.action == 'supersede' and decision.supersede_fact_id:
        await facts_repo.supersede_fact(
            session,
            old_fact_id=decision.supersede_fact_id,
            new_fact_id=row.id,
        )

    await facts_repo.record_dedup(session, user_id=user_id, dedupe_key=key, fact_id=row.id)
    return row.id
