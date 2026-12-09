import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import BriefingSnapshot

BRIEFING_HISTORY_CAP = 7


async def save_snapshot(
    session: AsyncSession,
    *,
    user_id: str,
    workflow_id: uuid.UUID | None,
    narrative_markdown: str,
    structured_payload: dict[str, Any],
) -> BriefingSnapshot:
    row = BriefingSnapshot(
        user_id=user_id,
        workflow_id=workflow_id,
        generated_at=datetime.now(UTC),
        narrative_markdown=narrative_markdown,
        structured_payload=structured_payload,
    )
    session.add(row)
    await session.flush()
    await _trim_history(session, user_id)
    return row


async def latest_for_user(session: AsyncSession, user_id: str) -> BriefingSnapshot | None:
    stmt = (
        select(BriefingSnapshot)
        .where(BriefingSnapshot.user_id == user_id)
        .order_by(BriefingSnapshot.generated_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def _trim_history(session: AsyncSession, user_id: str) -> None:
    stmt = (
        select(BriefingSnapshot.id)
        .where(BriefingSnapshot.user_id == user_id)
        .order_by(BriefingSnapshot.generated_at.desc())
        .offset(BRIEFING_HISTORY_CAP)
    )
    result = await session.execute(stmt)
    stale_ids = [row[0] for row in result.all()]
    if not stale_ids:
        return
    await session.execute(
        delete(BriefingSnapshot).where(BriefingSnapshot.id.in_(stale_ids))
    )
