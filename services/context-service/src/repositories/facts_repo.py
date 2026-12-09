import uuid
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import ContextFact, ContextIngestDedup


async def search_similar_facts(
    session: AsyncSession,
    *,
    user_id: str,
    embedding: list[float],
    limit: int,
    max_distance: float,
    fact_types: list[str] | None = None,
) -> list[tuple[ContextFact, float]]:
    distance = ContextFact.embedding.cosine_distance(embedding).label('distance')
    stmt = (
        select(ContextFact, distance)
        .where(ContextFact.user_id == user_id, ContextFact.active.is_(True))
        .order_by(distance)
        .limit(limit)
    )
    if fact_types:
        stmt = stmt.where(ContextFact.fact_type.in_(fact_types))
    result = await session.execute(stmt)
    rows: list[tuple[ContextFact, float]] = []
    for fact, dist in result.all():
        if dist is None or dist > max_distance:
            continue
        rows.append((fact, float(dist)))
    return rows


async def insert_fact(
    session: AsyncSession,
    *,
    user_id: str,
    fact_type: str,
    entity: str | None,
    summary: str,
    embedding: list[float],
    metadata: dict[str, Any],
    source: str,
    source_id: str,
) -> ContextFact:
    row = ContextFact(
        user_id=user_id,
        fact_type=fact_type,
        entity=entity,
        summary=summary,
        embedding=embedding,
        metadata_=metadata,
        source=source,
        source_id=source_id,
        active=True,
    )
    session.add(row)
    await session.flush()
    return row


async def supersede_fact(
    session: AsyncSession,
    *,
    old_fact_id: uuid.UUID,
    new_fact_id: uuid.UUID,
) -> None:
    await session.execute(
        update(ContextFact)
        .where(ContextFact.id == old_fact_id)
        .values(active=False, superseded_by_id=new_fact_id)
    )


async def get_dedup(
    session: AsyncSession,
    *,
    user_id: str,
    dedupe_key: str,
) -> ContextIngestDedup | None:
    stmt = select(ContextIngestDedup).where(
        ContextIngestDedup.user_id == user_id,
        ContextIngestDedup.dedupe_key == dedupe_key,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_active_facts(
    session: AsyncSession,
    *,
    user_id: str,
    page: int,
    page_size: int,
) -> tuple[list[ContextFact], int]:
    offset = max(page - 1, 0) * page_size
    count_stmt = select(func.count()).select_from(ContextFact).where(
        ContextFact.user_id == user_id,
        ContextFact.active.is_(True),
    )
    total = int((await session.execute(count_stmt)).scalar_one())
    stmt = (
        select(ContextFact)
        .where(ContextFact.user_id == user_id, ContextFact.active.is_(True))
        .order_by(ContextFact.updated_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all()), total


async def deactivate_fact(
    session: AsyncSession,
    *,
    user_id: str,
    fact_id: uuid.UUID,
) -> bool:
    stmt = (
        update(ContextFact)
        .where(ContextFact.id == fact_id, ContextFact.user_id == user_id)
        .values(active=False)
    )
    result = await session.execute(stmt)
    return (result.rowcount or 0) > 0


async def record_dedup(
    session: AsyncSession,
    *,
    user_id: str,
    dedupe_key: str,
    fact_id: uuid.UUID,
) -> None:
    session.add(
        ContextIngestDedup(user_id=user_id, dedupe_key=dedupe_key, fact_id=fact_id)
    )
    await session.flush()
