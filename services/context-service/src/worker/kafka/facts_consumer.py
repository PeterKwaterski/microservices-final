import asyncio
import json
import logging

from aiokafka import AIOKafkaConsumer
from observability import kafka_metrics_for_service, process_kafka_message
from pydantic import ValidationError

from config import (
    KAFKA_BOOTSTRAP_SERVERS,
    KAFKA_CONSUMER_GROUP,
    KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED,
)
from db.session import async_session_factory
from schemas.context import FactsProposedEvent
from services.merge import ingest_proposed_fact

logger = logging.getLogger(__name__)
_metrics = kafka_metrics_for_service('context-service')


async def run_facts_proposed_consumer(stop_event: asyncio.Event) -> None:
    consumer = AIOKafkaConsumer(
        KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED,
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
                    topic = message.topic or KAFKA_TOPIC_CONTEXT_FACTS_PROPOSED

                    async def _handle(msg=message) -> None:
                        try:
                            raw = json.loads(msg.value.decode('utf-8'))
                            event = FactsProposedEvent.model_validate(raw)
                            await handle_facts_proposed(event)
                        except ValidationError:
                            logger.exception('invalid facts.proposed payload')
                        except Exception:
                            logger.exception('facts.proposed handler failed')
                        await consumer.commit()

                    await process_kafka_message(_metrics, topic=topic, handler=_handle)
    finally:
        await consumer.stop()


async def handle_facts_proposed(event: FactsProposedEvent) -> None:
    if not event.facts:
        return
    async with async_session_factory() as session:
        try:
            for fact in event.facts:
                if fact.confidence < 0.3:
                    continue
                await ingest_proposed_fact(
                    session,
                    user_id=event.user_id,
                    source=event.source,
                    source_id=event.source_id,
                    proposal=fact,
                )
            await session.commit()
        except Exception:
            await session.rollback()
            raise
