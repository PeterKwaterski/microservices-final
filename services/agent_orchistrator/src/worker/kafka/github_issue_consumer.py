import asyncio
import json
import logging

from aiokafka import AIOKafkaConsumer
from observability import kafka_metrics_for_service, process_kafka_message

from config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_CONSUMER_GROUP, KAFKA_TOPIC_GITHUB_INGESTED
from services.github_dispatcher import dispatch_github_workflows

logger = logging.getLogger(__name__)
_metrics = kafka_metrics_for_service('agent-orchestrator')
TOPIC = KAFKA_TOPIC_GITHUB_INGESTED


async def run_github_issue_consumer(stop_event: asyncio.Event) -> None:
    consumer = AIOKafkaConsumer(
        TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=f'{KAFKA_CONSUMER_GROUP}-github',
        enable_auto_commit=False,
        auto_offset_reset='earliest',
    )
    await consumer.start()
    try:
        while not stop_event.is_set():
            try:
                records = await asyncio.wait_for(consumer.getmany(timeout_ms=1000), timeout=2.0)
            except TimeoutError:
                continue
            for _tp, messages in records.items():
                for message in messages:
                    payload = json.loads(message.value.decode('utf-8'))
                    topic = message.topic or TOPIC

                    async def _handle(pl: dict = payload) -> None:
                        await dispatch_github_workflows(pl)
                        await consumer.commit()

                    await process_kafka_message(_metrics, topic=topic, handler=_handle)
    finally:
        await consumer.stop()
