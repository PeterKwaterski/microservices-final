import os
import re

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

_EXCLUDED = ('/metrics', '/health', '/openapi.json', '/docs', '/redoc')


def metrics_enabled() -> bool:
    return os.getenv('METRICS_ENABLED', 'true').lower() not in ('0', 'false', 'no', 'off')


def normalize_service_name(service_name: str) -> str:
    normalized = re.sub(r'[^a-zA-Z0-9_]', '_', service_name.strip().lower())
    return normalized or 'service'


def configure_metrics(app: FastAPI, *, service_name: str) -> None:
    if not metrics_enabled():
        return
    namespace = normalize_service_name(service_name)
    instrumentator = Instrumentator(
        should_group_status_codes=False,
        should_ignore_untemplated=True,
        should_instrument_requests_inprogress=True,
        excluded_handlers=list(_EXCLUDED),
    ).instrument(
        app,
        # Metric names already start with "http_", so the namespace alone gives
        # "<service>_http_requests_total" (a subsystem here doubled it to "_http_http_").
        metric_namespace=namespace,
    )
    instrumentator.expose(app, endpoint='/metrics', include_in_schema=False)
