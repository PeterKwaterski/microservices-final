import pytest

from observability.kafka import KafkaMessageMetrics

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_process_kafka_message_records_success():
    from observability import process_kafka_message

    metrics = KafkaMessageMetrics('email-sync-test')

    async def handler() -> None:
        return None

    ok = await process_kafka_message(metrics, topic='test.topic', handler=handler)
    assert ok is True
