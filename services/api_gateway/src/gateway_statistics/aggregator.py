from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import Any

from clients.prometheus import PrometheusQueryClient
from schemas.statistics import (
    EndpointLatencyMs,
    EndpointSeriesPoint,
    EndpointStatistics,
    ErrorSample,
    ServiceStatistics,
    StatisticsResponse,
)
from gateway_statistics.promql import PromQLBuilder, builder_for_service, kafka_error_topics
from gateway_statistics.registry import KNOWN_SERVICES


def _metric_value(result_row: dict[str, Any]) -> float:
    value = result_row.get('value')
    if isinstance(value, list) and len(value) >= 2:
        try:
            number = float(value[1])
        except (TypeError, ValueError):
            return 0.0
        # Prometheus returns NaN/Inf for idle series (e.g. 0/0, no histogram samples).
        return number if math.isfinite(number) else 0.0
    return 0.0


def _endpoint_key(labels: dict[str, Any]) -> tuple[str, str]:
    return str(labels.get('method', '')), str(labels.get('handler', ''))


class StatisticsAggregator:
    def __init__(self, client: PrometheusQueryClient) -> None:
        self._client = client

    async def collect(
        self,
        *,
        window: str,
        service_filter: str | None = None,
    ) -> StatisticsResponse:
        service_ids = (
            [service_filter]
            if service_filter
            else sorted(KNOWN_SERVICES.keys())
        )
        services: list[ServiceStatistics] = []
        for service_id in service_ids:
            try:
                services.append(await self._collect_service(service_id, window))
            except ValueError:
                continue
        return StatisticsResponse(
            generated_at=datetime.now(UTC),
            window=window,
            services=services,
        )

    async def _collect_service(self, service_id: str, window: str) -> ServiceStatistics:
        builder = builder_for_service(service_id)
        counts = await self._client.query(builder.request_counts_by_endpoint(window))
        statuses = await self._client.query(builder.status_counts_by_endpoint(window))
        error_rates = await self._client.query(builder.error_rate_by_endpoint(window))
        avg_latency = await self._client.query(builder.latency_avg_ms(window))
        p50 = await self._client.query(builder.latency_quantile(window, 0.5))
        p95 = await self._client.query(builder.latency_quantile(window, 0.95))

        endpoints = self._merge_endpoints(
            counts,
            statuses,
            error_rates,
            avg_latency,
            p50,
            p95,
        )
        series = await self._hourly_series(builder, window)
        errors = await self._kafka_errors(service_id, window)
        return ServiceStatistics(
            service_id=service_id,
            endpoints=endpoints,
            kafka_errors=errors,
            series=series,
        )

    def _merge_endpoints(
        self,
        counts: list[dict[str, Any]],
        statuses: list[dict[str, Any]],
        error_rates: list[dict[str, Any]],
        avg_latency: list[dict[str, Any]],
        p50: list[dict[str, Any]],
        p95: list[dict[str, Any]],
    ) -> list[EndpointStatistics]:
        status_map: dict[tuple[str, str], dict[str, int]] = {}
        for row in statuses:
            labels = row.get('metric') or {}
            key = _endpoint_key(labels)
            status = str(labels.get('status', 'unknown'))
            count = int(round(_metric_value(row)))
            bucket = status_map.setdefault(key, {})
            bucket[status] = bucket.get(status, 0) + count

        error_map = {
            _endpoint_key(row.get('metric') or {}): _metric_value(row) for row in error_rates
        }
        avg_map = {
            _endpoint_key(row.get('metric') or {}): _metric_value(row) for row in avg_latency
        }
        p50_map = {_endpoint_key(row.get('metric') or {}): _metric_value(row) for row in p50}
        p95_map = {_endpoint_key(row.get('metric') or {}): _metric_value(row) for row in p95}

        endpoints: dict[tuple[str, str], EndpointStatistics] = {}
        for row in counts:
            labels = row.get('metric') or {}
            key = _endpoint_key(labels)
            request_count = int(round(_metric_value(row)))
            if request_count == 0 and key not in status_map:
                continue
            endpoints[key] = EndpointStatistics(
                method=key[0],
                route=key[1],
                request_count=request_count,
                status_counts=status_map.get(key, {}),
                error_rate=error_map.get(key, 0.0) or 0.0,
                latency_ms=EndpointLatencyMs(
                    avg=avg_map.get(key, 0.0) or 0.0,
                    p50=p50_map.get(key, 0.0) or 0.0,
                    p95=p95_map.get(key, 0.0) or 0.0,
                ),
            )
        return sorted(endpoints.values(), key=lambda e: (-e.request_count, e.route, e.method))

    async def _hourly_series(
        self,
        builder: PromQLBuilder,
        window: str,
    ) -> list[EndpointSeriesPoint]:
        if window == '1h':
            return []
        promql, range_window, step = builder.hourly_request_series(window)
        matrix = await self._client.query_range(promql, window=range_window, step=step)
        points: list[EndpointSeriesPoint] = []
        for row in matrix:
            labels = row.get('metric') or {}
            method, route = _endpoint_key(labels)
            values = row.get('values') or []
            for ts, raw in values:
                try:
                    count = float(raw)
                except (TypeError, ValueError):
                    count = 0.0
                points.append(
                    EndpointSeriesPoint(
                        method=method,
                        route=route,
                        timestamp=datetime.fromtimestamp(float(ts), tz=UTC),
                        request_count=count,
                    )
                )
        return points

    async def _kafka_errors(self, service_id: str, window: str) -> list[ErrorSample]:
        promql = kafka_error_topics(service_id, window)
        rows = await self._client.query(promql)
        errors: list[ErrorSample] = []
        for row in rows:
            labels = row.get('metric') or {}
            count = int(round(_metric_value(row)))
            if count <= 0:
                continue
            errors.append(
                ErrorSample(
                    source='kafka',
                    topic=str(labels.get('topic', '')),
                    count=count,
                    status=str(labels.get('status', 'error')),
                )
            )
        return errors
