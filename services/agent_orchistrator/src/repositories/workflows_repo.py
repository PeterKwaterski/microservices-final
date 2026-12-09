import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Workflow


async def list_workflows(session: AsyncSession, user_id: str) -> list[Workflow]:
    stmt = (
        select(Workflow)
        .where(Workflow.user_id == user_id)
        .order_by(Workflow.priority.asc(), Workflow.created_at.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_workflow(
    session: AsyncSession, user_id: str, workflow_id: uuid.UUID
) -> Workflow | None:
    stmt = select(Workflow).where(
        Workflow.user_id == user_id, Workflow.id == workflow_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_enabled_by_trigger(
    session: AsyncSession, user_id: str, trigger_type: str
) -> list[Workflow]:
    stmt = (
        select(Workflow)
        .where(
            Workflow.user_id == user_id,
            Workflow.trigger_type == trigger_type,
            Workflow.enabled.is_(True),
            Workflow.compile_error.is_(None),
            Workflow.compiled_steps.is_not(None),
        )
        .order_by(Workflow.priority.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def list_scheduled_enabled(session: AsyncSession) -> list[Workflow]:
    stmt = (
        select(Workflow)
        .where(
            Workflow.trigger_type == 'schedule',
            Workflow.enabled.is_(True),
            Workflow.compile_error.is_(None),
            Workflow.compiled_steps.is_not(None),
        )
        .order_by(Workflow.user_id, Workflow.priority.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_by_system_key(
    session: AsyncSession, user_id: str, system_key: str
) -> Workflow | None:
    stmt = select(Workflow).where(
        Workflow.user_id == user_id, Workflow.system_key == system_key
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def insert_workflow(session: AsyncSession, row: Workflow) -> Workflow:
    session.add(row)
    await session.flush()
    return row


async def update_workflow_fields(
    session: AsyncSession,
    workflow_id: uuid.UUID,
    user_id: str,
    **fields: Any,
) -> Workflow | None:
    fields['updated_at'] = datetime.now(UTC)
    stmt = (
        update(Workflow)
        .where(Workflow.id == workflow_id, Workflow.user_id == user_id)
        .values(**fields)
        .returning(Workflow)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def delete_workflow(
    session: AsyncSession, user_id: str, workflow_id: uuid.UUID
) -> bool:
    stmt = delete(Workflow).where(
        Workflow.id == workflow_id,
        Workflow.user_id == user_id,
        Workflow.is_system.is_(False),
    )
    result = await session.execute(stmt)
    return (result.rowcount or 0) > 0
