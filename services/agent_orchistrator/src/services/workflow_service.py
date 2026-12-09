import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Workflow
from repositories import workflows_repo
from schemas.workflows import (
    WorkflowCreate,
    WorkflowResponse,
    WorkflowUpdate,
)
from services.compile_workflow import compile_workflow
from services.workflow_seed import ensure_system_workflows


def to_response(row: Workflow) -> WorkflowResponse:
    return WorkflowResponse(
        id=row.id,
        user_id=row.user_id,
        name=row.name,
        instructions=row.instructions,
        trigger_type=row.trigger_type,  # type: ignore[arg-type]
        cron_expression=row.cron_expression,
        timezone=row.timezone,
        priority=row.priority,
        enabled=row.enabled,
        is_system=row.is_system,
        system_key=row.system_key,
        compiled_steps=row.compiled_steps,
        compile_error=row.compile_error,
        last_compiled_at=row.last_compiled_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


async def ensure_user(session: AsyncSession, user_id: str) -> None:
    await ensure_system_workflows(session, user_id)


async def list_for_user(session: AsyncSession, user_id: str) -> list[WorkflowResponse]:
    await ensure_user(session, user_id)
    rows = await workflows_repo.list_workflows(session, user_id)
    return [to_response(row) for row in rows]


async def create_workflow(
    session: AsyncSession, user_id: str, body: WorkflowCreate
) -> WorkflowResponse:
    await ensure_user(session, user_id)
    if body.enabled and body.instructions.strip():
        pass
    row = Workflow(
        user_id=user_id,
        name=body.name,
        instructions=body.instructions,
        trigger_type=body.trigger_type,
        cron_expression=body.cron_expression,
        timezone=body.timezone,
        priority=body.priority,
        enabled=False,
        is_system=False,
    )
    row = await workflows_repo.insert_workflow(session, row)
    compiled = await compile_workflow(session, row)
    if body.enabled:
        if compiled.compile_error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=compiled.compile_error,
            )
        compiled = await workflows_repo.update_workflow_fields(
            session,
            compiled.id,
            user_id,
            enabled=True,
            updated_at=datetime.now(UTC),
        )
        return to_response(compiled or row)
    return to_response(compiled)


async def update_workflow(
    session: AsyncSession,
    user_id: str,
    workflow_id: uuid.UUID,
    body: WorkflowUpdate,
) -> WorkflowResponse:
    row = await workflows_repo.get_workflow(session, user_id, workflow_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Workflow not found')
    fields = body.model_dump(exclude_unset=True)
    wants_enable = fields.pop('enabled', None)
    if 'instructions' in fields or any(
        k in fields for k in ('trigger_type', 'name')
    ):
        row = await workflows_repo.update_workflow_fields(
            session, workflow_id, user_id, **fields
        )
        assert row is not None
        row = await compile_workflow(session, row)
    elif fields:
        row = await workflows_repo.update_workflow_fields(
            session, workflow_id, user_id, **fields
        )
    assert row is not None
    if wants_enable is True:
        if row.compile_error or not row.compiled_steps:
            raise HTTPException(
                status_code=400,
                detail=row.compile_error or 'Workflow must compile before enabling',
            )
        row = await workflows_repo.update_workflow_fields(
            session, workflow_id, user_id, enabled=True
        )
    elif wants_enable is False:
        row = await workflows_repo.update_workflow_fields(
            session, workflow_id, user_id, enabled=False
        )
    return to_response(row)  # type: ignore[arg-type]


async def delete_workflow(
    session: AsyncSession, user_id: str, workflow_id: uuid.UUID
) -> None:
    deleted = await workflows_repo.delete_workflow(session, user_id, workflow_id)
    if not deleted:
        raise HTTPException(status_code=404, detail='Workflow not found or is system')


async def get_workflow(
    session: AsyncSession, user_id: str, workflow_id: uuid.UUID
) -> WorkflowResponse:
    await ensure_user(session, user_id)
    row = await workflows_repo.get_workflow(session, user_id, workflow_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Workflow not found')
    return to_response(row)


async def force_compile(
    session: AsyncSession, user_id: str, workflow_id: uuid.UUID
) -> WorkflowResponse:
    row = await workflows_repo.get_workflow(session, user_id, workflow_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Workflow not found')
    row = await compile_workflow(session, row)
    return to_response(row)
