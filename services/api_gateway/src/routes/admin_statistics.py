from fastapi import APIRouter, Depends, HTTPException, Query, status

from clients.prometheus import PrometheusQueryClient, PrometheusQueryError
from config import PROMETHEUS_URL
from middleware.authentication import require_admin
from schemas.statistics import StatisticsResponse
from gateway_statistics.aggregator import StatisticsAggregator
from gateway_statistics.registry import KNOWN_SERVICES, VALID_WINDOWS

router = APIRouter(prefix='/admin', tags=['admin'])


def _prometheus_client() -> PrometheusQueryClient:
    if not PROMETHEUS_URL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='Prometheus is not configured',
        )
    return PrometheusQueryClient(PROMETHEUS_URL)


@router.get('/statistics', response_model=StatisticsResponse)
async def get_statistics(
    window: str = Query('24h', pattern='^(1h|24h|7d)$'),
    service: str | None = Query(None),
    _admin: object = Depends(require_admin),
) -> StatisticsResponse:
    if window not in VALID_WINDOWS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid window')
    if service is not None and service not in KNOWN_SERVICES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Unknown service')
    client = _prometheus_client()
    aggregator = StatisticsAggregator(client)
    try:
        return await aggregator.collect(window=window, service_filter=service)
    except PrometheusQueryError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
