import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from prometheus_client import Counter, Histogram

logger = logging.getLogger(__name__)

_MESSAGES: dict[str, Counter] = {}
_DURATIONS: dict[str, Histogram] = {}


def _metrics_for_service(service_name: str) -> tuple[Counter, Histogram]:
    if service_name not in _MESSAGES:
        _MESSAGES[service_name] = Counter(
            'kafka_messages_processed_total',
            'Kafka consumer messages processed',
            ['service', 'topic', 'status'],
        )
        _DURATIONS[service_name] = Histogram(
            'kafka_message_processing_seconds',
            'Kafka message handler duration in seconds',
            ['service', 'topic', 'status'],
            buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
        )
    return _MESSAGES[service_name], _DURATIONS[service_name]


class KafkaMessageMetrics:
    def __init__(self, service_name: str) -> None:
        self._service_name = service_name
        self._messages, self._durations = _metrics_for_service(service_name)

    def record(self, *, topic: str, status: str, duration_seconds: float) -> None:
        labels = {'service': self._service_name, 'topic': topic, 'status': status}
        self._messages.labels(**labels).inc()
        self._durations.labels(**labels).observe(duration_seconds)


async def process_kafka_message(
    metrics: KafkaMessageMetrics,
    *,
    topic: str,
    handler: Callable[[], Awaitable[Any]],
    on_failure: str = 'error',
) -> bool:
    """Run handler, record success/error metrics, return True on success."""
    start = time.perf_counter()
    try:
        await handler()
        duration = time.perf_counter() - start
        metrics.record(topic=topic, status='success', duration_seconds=duration)
        return True
    except Exception:
        duration = time.perf_counter() - start
        metrics.record(topic=topic, status=on_failure, duration_seconds=duration)
        logger.exception('Kafka handler failed topic=%s', topic)
        return False
