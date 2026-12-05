import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from config import HOST, PORT
from db.session import close_db, init_db
from routes.context import protected as context_router
from worker.kafka.facts_consumer import run_facts_proposed_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    stop_event = asyncio.Event()
    consumer_task = asyncio.create_task(
        run_facts_proposed_consumer(stop_event),
        name='facts-proposed-consumer',
    )
    logger.info('context service started')
    try:
        yield
    finally:
        stop_event.set()
        await consumer_task
        await close_db()


app = FastAPI(lifespan=lifespan)
app.include_router(context_router)


@app.get('/health')
async def health():
    return {'status': 'healthy'}


def main() -> None:
    uvicorn.run(app, host=HOST, port=PORT, log_level='info')


if __name__ == '__main__':
    main()