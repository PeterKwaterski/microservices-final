from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from schemas.workflows import (
    WorkflowCreate,
    WorkflowListResponse,
    WorkflowResponse,
    WorkflowRunRequest,
    WorkflowUpdate,
)
from services import workflow_service
from services.tools.execution_context import ExecutionContext
from services.workflow_executor import execute_workflow
from repositories import workflows_repo

router = APIRouter()
protected = APIRouter(dependencies=[Depends(require_caller)])


@protected.get('/workflows', response_model=WorkflowListResponse)
async def list_workflows_route(
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    items = await workflow_service.list_for_user(session, caller.user_id)
    return WorkflowListResponse(items=items)


@protected.post('/workflows', response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow_route(
    body: WorkflowCreate,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await workflow_service.create_workflow(session, caller.user_id, body)


@protected.patch('/workflows/{workflow_id}', response_model=WorkflowResponse)
async def update_workflow_route(
    workflow_id: UUID,
    body: WorkflowUpdate,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await workflow_service.update_workflow(
        session, caller.user_id, workflow_id, body
    )


@protected.delete('/workflows/{workflow_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow_route(
    workflow_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    await workflow_service.delete_workflow(session, caller.user_id, workflow_id)


@protected.post('/workflows/{workflow_id}/compile', response_model=WorkflowResponse)
async def compile_workflow_route(
    workflow_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await workflow_service.force_compile(session, caller.user_id, workflow_id)


@protected.post('/workflows/{workflow_id}/run')
async def run_workflow_route(
    workflow_id: UUID,
    body: WorkflowRunRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    row = await workflows_repo.get_workflow(session, caller.user_id, workflow_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Workflow not found')
    if not row.compiled_steps:
        raise HTTPException(status_code=400, detail='Workflow is not compiled')
    if row.trigger_type == 'email_ingest':
        ctx = ExecutionContext.from_manual(
            user_id=caller.user_id,
            email=caller.email,
            email_id=body.email_id,
            mailbox_email=body.mailbox_email or caller.email,
        )
    elif row.trigger_type == 'schedule':
        ctx = ExecutionContext.from_schedule(
            user_id=caller.user_id,
            email=caller.email,
        )
    else:
        ctx = ExecutionContext.from_manual(
            user_id=caller.user_id,
            email=caller.email,
            email_id=body.email_id,
            mailbox_email=body.mailbox_email or caller.email,
        )
    await execute_workflow(row, ctx)
    return {'status': 'ok'}


router.include_router(protected)
