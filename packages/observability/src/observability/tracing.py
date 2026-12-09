import os

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_TRACING_CONFIGURED = False
_HTTPX_CONFIGURED = False


def _tracing_enabled() -> bool:
    return os.getenv('OTEL_TRACING_ENABLED', 'true').lower() not in ('0', 'false', 'no', 'off')


def configure_tracing(app: FastAPI, *, service_name: str) -> None:
    global _TRACING_CONFIGURED
    if _TRACING_CONFIGURED or not _tracing_enabled():
        return
    endpoint = os.getenv('OTEL_EXPORTER_OTLP_ENDPOINT', '').strip()
    if not endpoint:
        return
    resource = Resource.create({'service.name': service_name})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=endpoint, insecure=True)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(
        app,
        excluded_urls=','.join(('/health', '/metrics')),
    )
    _TRACING_CONFIGURED = True


def configure_http_client_tracing() -> None:
    global _HTTPX_CONFIGURED
    if _HTTPX_CONFIGURED or not _tracing_enabled():
        return
    if not os.getenv('OTEL_EXPORTER_OTLP_ENDPOINT', '').strip():
        return
    HTTPXClientInstrumentor().instrument()
    _HTTPX_CONFIGURED = True
