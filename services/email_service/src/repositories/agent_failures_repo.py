from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import AGENT_FAILURE_BACKOFF_BASE_SECONDS
from db.models import AgentMailFailure


def _next_retry_at(retry_count: int) -> datetime:
    delay = AGENT_FAILURE_BACKOFF_BASE_SECONDS * (2 ** max(retry_count, 0))
    return datetime.now(UTC) + timedelta(seconds=delay)


async def upsert_failure(
    session: AsyncSession,
    *,
    user_id: str,
    email_id: UUID,
    mailbox_email: str | None,
    action: str,
    payload: dict,
    error: str,
) -> AgentMailFailure:
    stmt = select(AgentMailFailure).where(
        AgentMailFailure.user_id == user_id,
        AgentMailFailure.email_id == email_id,
        AgentMailFailure.action == action,
        AgentMailFailure.resolved_at.is_(None),
    )
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing is not None:
        existing.error = error
        existing.payload = payload
        if mailbox_email is not None:
            existing.mailbox_email = mailbox_email
        existing.retry_count = existing.retry_count + 1
        existing.next_retry_at = _next_retry_at(existing.retry_count)
        await session.flush()
        return existing

    row = AgentMailFailure(
        user_id=user_id,
        email_id=email_id,
        mailbox_email=mailbox_email,
        action=action,
        payload=payload,
        error=error,
        retry_count=0,
        next_retry_at=_next_retry_at(0),
    )
    session.add(row)
    await session.flush()
    return row


async def list_pending(
    session: AsyncSession,
    *,
    limit: int = 50,
) -> list[AgentMailFailure]:
    now = datetime.now(UTC)
    stmt = (
        select(AgentMailFailure)
        .where(
            AgentMailFailure.resolved_at.is_(None),
            AgentMailFailure.next_retry_at <= now,
        )
        .order_by(AgentMailFailure.next_retry_at)
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def resolve_failure(
    session: AsyncSession,
    failure_id: UUID,
) -> AgentMailFailure | None:
    stmt = select(AgentMailFailure).where(AgentMailFailure.id == failure_id)
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    if row is None or row.resolved_at is not None:
        return row
    row.resolved_at = datetime.now(UTC)
    await session.flush()
    return row


async def get_failure(session: AsyncSession, failure_id: UUID) -> AgentMailFailure | None:
    stmt = select(AgentMailFailure).where(AgentMailFailure.id == failure_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()