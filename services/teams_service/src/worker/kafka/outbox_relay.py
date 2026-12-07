import asyncio
import json
import logging

from aiokafka import AIOKafkaProducer
from sqlalchemy import text

from config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC_MESSAGE_INGESTED, OUTBOX_POLL_INTERVAL_SECONDS
from db.session import factory
from repositories.outbox_repo import fetch_pending, mark_published

logger = logging.getLogger(__name__)


async def run_outbox_relay(stop_event: asyncio.Event) -> None:
    producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
    await producer.start()
    try:
        while not stop_event.is_set():
            assert factory is not None
            async with factory() as session:
                pending = await fetch_pending(session, 20)
                for row in pending:
                    payload = row['payload']
                    if isinstance(payload, str):
                        payload = json.loads(payload)
                    await producer.send_and_wait(
                        KAFKA_TOPIC_MESSAGE_INGESTED,
                        json.dumps(payload).encode('utf-8'),
                        key=str(payload.get('user_id', '')).encode('utf-8'),
                    )
                    await mark_published(session, row['id'])
                await session.commit()
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=OUTBOX_POLL_INTERVAL_SECONDS)
            except TimeoutError:
                continue
    finally:
        await producer.stop()