import logging
from uuid import UUID

from db.session import async_session_factory, _ensure_engine
from middleware.internal_auth import CallerContext
from repositories import workflows_repo
from schemas.emails import IngestedEventPayload
from services.tools.execution_context import ExecutionContext
from services.workflow_executor import execute_workflow
from services.workflow_seed import ensure_system_workflows
from services.pipeline_failures import record_pipeline_failure

logger = logging.getLogger(__name__)


async def dispatch_ingest_workflows(raw: dict) -> None:
    payload = IngestedEventPayload.model_validate(raw)
    if payload.source == 'backfill' and payload.read is True:
        return

    caller = CallerContext(
        user_id=payload.user_id,
        email=payload.mailbox_email,
        authorization=None,
    )
    email_id = UUID(payload.email_id)
    event_dict = raw

    _ensure_engine()
    assert async_session_factory is not None
    async with async_session_factory() as session:
        await ensure_system_workflows(session, payload.user_id)
        workflows = await workflows_repo.list_enabled_by_trigger(
            session, payload.user_id, 'email_ingest'
        )
        await session.commit()

    if not workflows:
        logger.info('no enabled ingest workflows user=%s email_id=%s', payload.user_id, email_id)
        return

    ctx = ExecutionContext.from_ingest(payload)
    for workflow in workflows:
        try:
            await execute_workflow(workflow, ctx)
        except Exception as e:
            logger.exception(
                'workflow failed id=%s user=%s email_id=%s',
                workflow.id,
                payload.user_id,
                email_id,
            )
            await record_pipeline_failure(
                caller,
                email_id,
                payload.mailbox_email,
                {**event_dict, 'workflow_id': str(workflow.id)},
                str(e),
                action='workflow',
            )