import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from observability import bootstrap_observability

from config import RETRY_POLL_INTERVAL_SECONDS, WORKER_HOST, WORKER_PORT
from db.session import close_db, init_db
from routes.briefing import router as briefing_router
from routes.cron import router as cron_router
from routes.drafts import router as drafts_router
from routes.integrations import router as integrations_router
from routes.memory import router as memory_router
from routes.workflows import router as workflows_router
from worker.kafka.message_ingested_consumer import run_message_ingested_consumer
from worker.kafka.teams_ingested_consumer import run_teams_ingested_consumer
from worker.kafka.github_issue_consumer import run_github_issue_consumer
from worker.kafka.producer import close_producer
from worker.jobs.retry_failures import run_failure_retry_sweep
from routes.user_data import router as user_data_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def retry_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            await run_failure_retry_sweep()
        except Exception:
            logger.exception('failure retry sweep failed')
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=RETRY_POLL_INTERVAL_SECONDS)
        except TimeoutError:
            continue


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    stop_event = asyncio.Event()
    tasks = [
        asyncio.create_task(
            run_message_ingested_consumer(stop_event),
            name='message-ingested-consumer',
        ),
        asyncio.create_task(
            run_teams_ingested_consumer(stop_event),
            name='teams-ingested-consumer',
        ),
        asyncio.create_task(
            run_github_issue_consumer(stop_event),
            name='github-issue-consumer',
        ),
        asyncio.create_task(retry_loop(stop_event), name='failure-retry'),
    ]
    logger.info('agent orchestrator worker started')
    yield
    stop_event.set()
    for task in tasks:
        await task
    await close_producer()
    await close_db()


def create_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    bootstrap_observability(app, default_service_name='agent-orchestrator')
    app.include_router(drafts_router)
    app.include_router(user_data_router)
    app.include_router(workflows_router)
    app.include_router(integrations_router)
    app.include_router(briefing_router)
    app.include_router(memory_router)
    app.include_router(cron_router)

    @app.get('/health')
    async def health():
        return {'status': 'healthy'}

    return app


def main() -> None:
    app = create_app()
    uvicorn.run(app, host=WORKER_HOST, port=WORKER_PORT, log_level='info')


if __name__ == '__main__':
    main()
