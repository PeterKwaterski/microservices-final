import logging
from datetime import UTC, datetime

from croniter import croniter
from sqlalchemy.ext.asyncio import AsyncSession

from repositories import workflows_repo
from services.tools.execution_context import ExecutionContext
from services.workflow_executor import execute_workflow

logger = logging.getLogger(__name__)


def is_cron_due(cron_expression: str, tz_name: str, now: datetime | None = None) -> bool:
    now = now or datetime.now(UTC)
    _ = tz_name
    itr = croniter(cron_expression, now)
    prev_run = itr.get_prev(datetime)
    delta = (now - prev_run).total_seconds()
    return delta < 90


async def run_due_scheduled_workflows(
    session: AsyncSession,
    *,
    user_id: str | None = None,
) -> int:
    workflows = await workflows_repo.list_scheduled_enabled(session)
    ran = 0
    for workflow in workflows:
        if user_id and workflow.user_id != user_id:
            continue
        if not workflow.cron_expression:
            continue
        tz = workflow.timezone or 'UTC'
        if not is_cron_due(workflow.cron_expression, tz):
            continue
        ctx = ExecutionContext.from_schedule(
            user_id=workflow.user_id,
            email=None,
        )
        try:
            await execute_workflow(workflow, ctx)
            ran += 1
        except Exception:
            logger.exception('scheduled workflow failed id=%s', workflow.id)
    return ran
