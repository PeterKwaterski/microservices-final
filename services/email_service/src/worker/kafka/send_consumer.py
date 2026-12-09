import asyncio
import json
import logging

from aiokafka import AIOKafkaConsumer
from observability import kafka_metrics_for_service, process_kafka_message

from config import (
    DRAFT_SEND_MAX_RETRIES,
    KAFKA_BOOTSTRAP_SERVERS,
    KAFKA_SEND_CONSUMER_GROUP,
    KAFKA_TOPIC_DRAFT_SEND,
)
from db.session import init_db
from worker.jobs.send_draft import handle_draft_send

logger = logging.getLogger(__name__)
_metrics = kafka_metrics_for_service('email-sync')


async def run_send_consumer(stop_event: asyncio.Event) -> None:
    await init_db()
    consumer = AIOKafkaConsumer(
        KAFKA_TOPIC_DRAFT_SEND,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=KAFKA_SEND_CONSUMER_GROUP,
        enable_auto_commit=False,
        auto_offset_reset='earliest',
    )
    await consumer.start()
    try:
        while not stop_event.is_set():
            try:
                records = await asyncio.wait_for(
                    consumer.getmany(timeout_ms=1000, max_records=10),
                    timeout=2.0,
                )
            except TimeoutError:
                continue
            if stop_event.is_set():
                break
            for _tp, messages in records.items():
                for message in messages:
                    payload = json.loads(message.value.decode('utf-8'))
                    topic = message.topic or KAFKA_TOPIC_DRAFT_SEND

                    async def _handle(pl: dict = payload) -> None:
                        for attempt in range(1, DRAFT_SEND_MAX_RETRIES + 1):
                            try:
                                await handle_draft_send(pl, attempt=attempt)
                                await consumer.commit()
                                return
                            except Exception:
                                logger.exception(
                                    'draft.send attempt failed attempt=%s draft_id=%s',
                                    attempt,
                                    pl.get('draft_id'),
                                )
                                await asyncio.sleep(min(2**attempt, 30))
                        logger.error('draft.send not committed draft_id=%s', pl.get('draft_id'))
                        raise RuntimeError('draft.send exhausted retries')

                    await process_kafka_message(
                        _metrics,
                        topic=topic,
                        handler=_handle,
                        on_failure='exhausted',
                    )
    finally:
        await consumer.stop()
