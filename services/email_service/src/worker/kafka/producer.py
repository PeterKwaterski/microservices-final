from aiokafka import AIOKafkaProducer

from config import KAFKA_BOOTSTRAP_SERVERS

_producer: AIOKafkaProducer | None = None


async def get_producer() -> AIOKafkaProducer:
    global _producer
    if _producer is None:
        _producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS)
        await _producer.start()
    return _producer


async def publish_event(producer: AIOKafkaProducer, *, topic: str, key: str, value: bytes) -> None:
    await producer.send_and_wait(topic, value=value, key=key.encode('utf-8'))


async def close_producer() -> None:
    global _producer
    if _producer is not None:
        await _producer.stop()
        _producer = None
