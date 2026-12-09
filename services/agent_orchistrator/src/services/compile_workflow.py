from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from clients.llm.openai_provider import get_llm_provider
from db.models import Workflow
from repositories import workflows_repo
from schemas.workflows import CompiledWorkflow
from services.tool_catalog import resolved_tool_catalog


async def compile_workflow(session: AsyncSession, workflow: Workflow) -> Workflow:
    llm = get_llm_provider()
    tool_catalog = await resolved_tool_catalog(session, workflow.user_id)
    try:
        raw = await llm.compile_workflow_steps(
            name=workflow.name,
            instructions=workflow.instructions,
            trigger_type=workflow.trigger_type,
            tool_catalog=tool_catalog,
        )
        compiled = CompiledWorkflow.model_validate(raw)
        updated = await workflows_repo.update_workflow_fields(
            session,
            workflow.id,
            workflow.user_id,
            compiled_steps=compiled.model_dump(mode='json'),
            compile_error=None,
            last_compiled_at=datetime.now(UTC),
        )
        return updated or workflow
    except Exception as e:
        updated = await workflows_repo.update_workflow_fields(
            session,
            workflow.id,
            workflow.user_id,
            compile_error=str(e),
        )
        return updated or workflow
