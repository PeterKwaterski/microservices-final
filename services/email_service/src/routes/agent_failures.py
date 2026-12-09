from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from schemas.agent_failures import (
    AgentFailurePendingListResponse,
    AgentFailureResolveResponse,
    AgentFailureResponse,
    AgentFailureUpsertRequest,
)
from services.agent_failure_service import (
    list_pending_failures,
    record_failure,
    resolve_agent_failure,
)

router = APIRouter()
protected = APIRouter(prefix='/agent/failures', tags=['agent'], dependencies=[Depends(require_caller)])

router.include_router(protected)


@protected.post('', response_model=AgentFailureResponse)
async def upsert_agent_failure(
    body: AgentFailureUpsertRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await record_failure(caller, session, body)


@protected.get('/pending', response_model=AgentFailurePendingListResponse)
async def pending_agent_failures(
    session: AsyncSession = Depends(get_db),
    limit: int = 50,
):
    return await list_pending_failures(session, limit)


@protected.post('/{failure_id}/resolve', response_model=AgentFailureResolveResponse)
async def resolve_failure_route(
    failure_id: UUID,
    session: AsyncSession = Depends(get_db),
):
    return await resolve_agent_failure(failure_id, session)
