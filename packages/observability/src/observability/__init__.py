import os

from fastapi import FastAPI

from observability.kafka import KafkaMessageMetrics, process_kafka_message
from observability.metrics import configure_metrics, metrics_enabled
from observability.tracing import configure_http_client_tracing, configure_tracing


def service_name_from_env(default: str) -> str:
    value = os.getenv('OTEL_SERVICE_NAME', default).strip()
    return value or default


def bootstrap_observability(
    app: FastAPI,
    *,
    default_service_name: str,
    instrument_http_client: bool = False,
) -> str:
    service_name = service_name_from_env(default_service_name)
    configure_metrics(app, service_name=service_name)
    configure_tracing(app, service_name=service_name)
    if instrument_http_client:
        configure_http_client_tracing()
    return service_name


def kafka_metrics_for_service(default: str) -> KafkaMessageMetrics:
    return KafkaMessageMetrics(service_name_from_env(default))


__all__ = [
    'bootstrap_observability',
    'configure_metrics',
    'configure_tracing',
    'configure_http_client_tracing',
    'KafkaMessageMetrics',
    'kafka_metrics_for_service',
    'process_kafka_message',
    'metrics_enabled',
    'service_name_from_env',
]
