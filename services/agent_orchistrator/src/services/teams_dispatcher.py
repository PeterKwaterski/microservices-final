import logging

from db.session import async_session_factory, _ensure_engine
from middleware.internal_auth import CallerContext
from repositories import workflows_repo
from schemas.teams import TeamsIngestedEventPayload
from services.tools.execution_context import ExecutionContext
from services.workflow_executor import execute_workflow
from services.workflow_seed import ensure_system_workflows

logger = logging.getLogger(__name__)


async def dispatch_teams_workflows(raw: dict) -> None:
    payload = TeamsIngestedEventPayload.model_validate(raw)
    caller = CallerContext(user_id=payload.user_id, email=payload.account_key, authorization=None)
    _ensure_engine()
    assert async_session_factory is not None
    async with async_session_factory() as session:
        await ensure_system_workflows(session, payload.user_id)
        workflows = await workflows_repo.list_enabled_by_trigger(
            session, payload.user_id, 'teams_ingest'
        )
        await session.flush()
    if not workflows:
        return
    ctx = ExecutionContext(caller=caller, event=payload.model_dump(mode='json'))
    for workflow in workflows:
        try:
            await execute_workflow(workflow, ctx)
        except Exception:
            logger.exception('teams workflow failed workflow_id=%s', workflow.id)