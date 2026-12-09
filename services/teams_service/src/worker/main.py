import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from observability import bootstrap_observability

from config import DELTA_SYNC_INTERVAL_SECONDS, WORKER_HOST, WORKER_PORT
from db.session import init_db
from worker.http.webhooks import router as webhooks_router
from worker.jobs.delta_sync import run_teams_delta_sweep
from worker.jobs.live_sync import ensure_teams_subscriptions
from worker.kafka.connection_consumer import run_connection_consumer
from worker.kafka.outbox_relay import run_outbox_relay

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def subscription_loop(stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await ensure_teams_subscriptions()
        except Exception:
            logger.exception('teams subscription loop')
        try:
            await asyncio.wait_for(stop.wait(), timeout=3600)
        except TimeoutError:
            continue


async def delta_loop(stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await run_teams_delta_sweep()
        except Exception:
            logger.exception('teams delta sweep')
        try:
            await asyncio.wait_for(stop.wait(), timeout=DELTA_SYNC_INTERVAL_SECONDS)
        except TimeoutError:
            continue


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    stop = asyncio.Event()
    tasks = [
        asyncio.create_task(run_outbox_relay(stop)),
        asyncio.create_task(run_connection_consumer(stop)),
        asyncio.create_task(delta_loop(stop)),
        asyncio.create_task(subscription_loop(stop)),
    ]
    yield
    stop.set()
    for t in tasks:
        await t


def create_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    bootstrap_observability(app, default_service_name='teams-sync')
    app.include_router(webhooks_router)

    @app.get('/health')
    async def health():
        return {'status': 'healthy'}

    return app


def main():
    uvicorn.run(create_app(), host=WORKER_HOST, port=WORKER_PORT)


if __name__ == '__main__':
    main()
