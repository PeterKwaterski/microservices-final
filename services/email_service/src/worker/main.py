import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from observability import bootstrap_observability

from config import (
    DELTA_SYNC_INTERVAL_SECONDS,
    SUBSCRIPTION_RENEW_INTERVAL_SECONDS,
    WORKER_HOST,
    WORKER_PORT,
)
from worker.http.webhooks import router as webhooks_router
from worker.jobs.delta_sync import run_delta_sync_sweep
from worker.jobs.live_sync import renew_expiring_subscriptions
from worker.kafka.connection_consumer import run_connection_consumer
from worker.kafka.outbox_relay import run_outbox_relay_loop
from worker.kafka.send_consumer import run_send_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    stop_event = asyncio.Event()
    tasks = [
        asyncio.create_task(run_outbox_relay_loop(stop_event), name='outbox-relay'),
        asyncio.create_task(run_connection_consumer(stop_event), name='connection-consumer'),
        asyncio.create_task(run_send_consumer(stop_event), name='send-consumer'),
        asyncio.create_task(renewal_loop(stop_event), name='subscription-renewal'),
        asyncio.create_task(delta_sync_loop(stop_event), name='delta-sync'),
    ]
    logger.info('email-sync worker started')
    yield
    stop_event.set()
    for task in tasks:
        await task


async def renewal_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            await renew_expiring_subscriptions()
        except Exception:
            logger.exception('subscription renewal sweep failed')
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=SUBSCRIPTION_RENEW_INTERVAL_SECONDS)
        except TimeoutError:
            continue


async def delta_sync_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        try:
            await run_delta_sync_sweep()
        except Exception:
            logger.exception('delta sync sweep failed')
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=DELTA_SYNC_INTERVAL_SECONDS)
        except TimeoutError:
            continue


def create_app() -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    bootstrap_observability(app, default_service_name='email-sync')
    app.include_router(webhooks_router)

    @app.get('/health')
    async def health():
        return {'status': 'healthy'}

    return app


def main() -> None:
    app = create_app()
    uvicorn.run(app, host=WORKER_HOST, port=WORKER_PORT, log_level='info')


if __name__ == '__main__':
    main()
