import asyncio
import json
import logging

from config import KAFKA_BOOTSTRAP_SERVERS, OUTBOX_POLL_INTERVAL_SECONDS
from db.session import async_session_factory, init_db
from repositories.outbox_repo import fetch_unpublished_batch, mark_published
from services.outbox_payloads import kafka_partition_key, kafka_topic_for_event_type
from worker.kafka.producer import close_producer, get_producer, publish_event

logger = logging.getLogger(__name__)


async def relay_outbox_once() -> int:
    published = 0
    async with async_session_factory() as session:
        batch = await fetch_unpublished_batch(session, limit=100)
        if not batch:
            return 0
        producer = await get_producer()
        for event in batch:
            key = kafka_partition_key(event.payload)
            topic = kafka_topic_for_event_type(event.event_type)
            await publish_event(
                producer,
                topic=topic,
                key=key,
                value=json.dumps(event.payload).encode('utf-8'),
            )
            await mark_published(session, event.id)
            published += 1
        await session.commit()
    return published


async def run_outbox_relay_loop(stop_event: asyncio.Event) -> None:
    await init_db()
    while not stop_event.is_set():
        try:
            count = await relay_outbox_once()
            if count:
                logger.info('outbox relay published=%s', count)
        except Exception:
            logger.exception('outbox relay failed')
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=OUTBOX_POLL_INTERVAL_SECONDS)
        except TimeoutError:
            continue
    await close_producer()