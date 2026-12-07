import asyncio
import json
import logging

from aiokafka import AIOKafkaConsumer

from config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_CONSUMER_GROUP
from services.github_dispatcher import dispatch_github_workflows

logger = logging.getLogger(__name__)
TOPIC = __import__('os').getenv('KAFKA_TOPIC_GITHUB_INGESTED', 'github.issue.ingested')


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
                    try:
                        await dispatch_github_workflows(payload)
                        await consumer.commit()
                    except Exception:
                        logger.exception('github ingest handler failed')
    finally:
        await consumer.stop()