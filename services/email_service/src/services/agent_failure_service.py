from typing import cast
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from middleware.internal_auth import CallerContext
from repositories.agent_failures_repo import list_pending, resolve_failure, upsert_failure
from schemas.agent_failures import (
    AgentFailureAction,
    AgentFailurePendingListResponse,
    AgentFailureResolveResponse,
    AgentFailureResponse,
    AgentFailureUpsertRequest,
)


def to_response(row) -> AgentFailureResponse:
    return AgentFailureResponse(
        id=row.id,
        user_id=row.user_id,
        email_id=row.email_id,
        mailbox_email=row.mailbox_email,
        action=cast(AgentFailureAction, row.action),
        payload=row.payload,
        error=row.error,
        retry_count=row.retry_count,
        next_retry_at=row.next_retry_at,
        resolved_at=row.resolved_at,
        created_at=row.created_at,
    )


async def record_failure(
    caller: CallerContext,
    session: AsyncSession,
    body: AgentFailureUpsertRequest,
) -> AgentFailureResponse:
    row = await upsert_failure(
        session,
        user_id=caller.user_id,
        email_id=body.email_id,
        mailbox_email=body.mailbox_email,
        action=body.action,
        payload=body.payload,
        error=body.error,
    )
    await session.commit()
    return to_response(row)


async def list_pending_failures(
    session: AsyncSession,
    limit: int,
) -> AgentFailurePendingListResponse:
    rows = await list_pending(session, limit=limit)
    return AgentFailurePendingListResponse(items=[to_response(row) for row in rows])


async def resolve_agent_failure(
    failure_id: UUID,
    session: AsyncSession,
) -> AgentFailureResolveResponse:
    row = await resolve_failure(session, failure_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Failure not found')
    if row.resolved_at is None:
        await session.commit()
    return AgentFailureResolveResponse(id=failure_id, resolved=row.resolved_at is not None)
