import json
import logging

from aiokafka import AIOKafkaProducer

from config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC_CONNECTION_CHANGED

logger = logging.getLogger(__name__)

_producer: AIOKafkaProducer | None = None


async def get_producer() -> AIOKafkaProducer:
    global _producer
    if _producer is None:
        _producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
        await _producer.start()
    return _producer


async def close_producer() -> None:
    global _producer
    if _producer is not None:
        await _producer.stop()
        _producer = None


async def publish_connection_changed(
    *,
    user_id: str,
    account_key: str,
    provider: str,
    capabilities: list[str],
    event: str = 'linked',
    backfill_max_messages: int | None = None,
) -> None:
    payload = {
        'event_version': 2,
        'event': event,
        'user_id': user_id,
        'mailbox_email': account_key,
        'account_key': account_key,
        'provider': provider,
        'capabilities': capabilities,
    }
    if backfill_max_messages is not None:
        payload['backfill_max_messages'] = backfill_max_messages
    try:
        producer = await get_producer()
        await producer.send_and_wait(
            KAFKA_TOPIC_CONNECTION_CHANGED,
            json.dumps(payload).encode('utf-8'),
            key=user_id.encode('utf-8'),
        )
    except Exception:
        logger.exception('failed to publish connection.changed')
