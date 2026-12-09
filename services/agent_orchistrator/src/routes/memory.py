from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from schemas.workflows import MemoryCommandRequest, MemoryCommandResponse
from services import memory_service
from services.workflow_seed import ensure_system_workflows

router = APIRouter()
protected = APIRouter(dependencies=[Depends(require_caller)])


@protected.get('/memory/facts')
async def list_memory_facts_route(
    page: int = 1,
    page_size: int = 50,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    await ensure_system_workflows(session, caller.user_id)
    return await memory_service.list_facts(caller, page=page, page_size=page_size)


@protected.post('/memory/facts/{fact_id}/deactivate', status_code=204)
async def deactivate_fact_route(
    fact_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    await ensure_system_workflows(session, caller.user_id)
    await memory_service.deactivate_fact(caller, fact_id)


@protected.post('/memory/command', response_model=MemoryCommandResponse)
async def memory_command_route(
    body: MemoryCommandRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    await ensure_system_workflows(session, caller.user_id)
    return await memory_service.apply_memory_command(caller, body.instruction)


router.include_router(protected)
