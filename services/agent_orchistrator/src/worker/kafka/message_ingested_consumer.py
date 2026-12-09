import asyncio
import json
import logging

from aiokafka import AIOKafkaConsumer
from observability import kafka_metrics_for_service, process_kafka_message

from config import (
    KAFKA_BOOTSTRAP_SERVERS,
    KAFKA_CONSUMER_GROUP,
    KAFKA_TOPIC_MESSAGE_INGESTED,
)
from worker.jobs.process_ingested import process_ingested_event

logger = logging.getLogger(__name__)
_metrics = kafka_metrics_for_service('agent-orchestrator')


async def run_message_ingested_consumer(stop_event: asyncio.Event) -> None:
    consumer = AIOKafkaConsumer(
        KAFKA_TOPIC_MESSAGE_INGESTED,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=KAFKA_CONSUMER_GROUP,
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
                    topic = message.topic or KAFKA_TOPIC_MESSAGE_INGESTED

                    async def _handle(pl: dict = payload) -> None:
                        try:
                            await process_ingested_event(pl)
                        except Exception:
                            logger.exception(
                                'message.ingested handler failed payload=%s',
                                pl,
                            )
                        await consumer.commit()

                    await process_kafka_message(_metrics, topic=topic, handler=_handle)
    finally:
        await consumer.stop()
