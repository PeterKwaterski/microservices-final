import logging

from db.session import async_session_factory, _ensure_engine
from middleware.internal_auth import CallerContext
from repositories import workflows_repo
from services.tools.execution_context import ExecutionContext
from services.workflow_executor import execute_workflow
from services.workflow_seed import ensure_system_workflows

logger = logging.getLogger(__name__)


async def dispatch_github_workflows(raw: dict) -> None:
    user_id = raw.get('user_id')
    if not user_id:
        return
    caller = CallerContext(user_id=user_id, email=None, authorization=None)
    _ensure_engine()
    assert async_session_factory is not None
    async with async_session_factory() as session:
        await ensure_system_workflows(session, user_id)
        workflows = await workflows_repo.list_enabled_by_trigger(
            session, user_id, 'github_ingest'
        )
        await session.flush()
    if not workflows:
        logger.debug('no github_ingest workflows user=%s', user_id)
        return
    ctx = ExecutionContext(caller=caller, event=raw)
    for workflow in workflows:
        try:
            await execute_workflow(workflow, ctx)
        except Exception:
            logger.exception('github workflow failed id=%s', workflow.id)