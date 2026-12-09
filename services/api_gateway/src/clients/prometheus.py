from __future__ import annotations

import time
from typing import Any

import httpx2


class PrometheusQueryError(RuntimeError):
    pass


class PrometheusQueryClient:
    def __init__(self, base_url: str, *, timeout: float = 30.0) -> None:
        self._base_url = base_url.rstrip('/')
        self._timeout = timeout

    async def query(self, promql: str) -> list[dict[str, Any]]:
        return await self._request('query', promql)

    async def query_range(
        self,
        promql: str,
        *,
        window: str,
        step: str,
    ) -> list[dict[str, Any]]:
        return await self._request_range('query_range', promql, window=window, step=step)

    async def _request(self, endpoint: str, promql: str) -> list[dict[str, Any]]:
        url = f'{self._base_url}/api/v1/{endpoint}'
        async with httpx2.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(url, params={'query': promql})
        return self._parse_vector(response.json())

    async def _request_range(
        self,
        endpoint: str,
        promql: str,
        *,
        window: str,
        step: str,
    ) -> list[dict[str, Any]]:
        url = f'{self._base_url}/api/v1/{endpoint}'
        end = time.time()
        start = end - _window_seconds(window)
        async with httpx2.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(
                url,
                params={
                    'query': promql,
                    'start': start,
                    'end': end,
                    'step': step,
                },
            )
        return self._parse_matrix(response.json())

    def _parse_vector(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        if payload.get('status') != 'success':
            raise PrometheusQueryError(payload.get('error', 'prometheus query failed'))
        data = payload.get('data') or {}
        return list(data.get('result') or [])

    def _parse_matrix(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        if payload.get('status') != 'success':
            raise PrometheusQueryError(payload.get('error', 'prometheus query_range failed'))
        data = payload.get('data') or {}
        return list(data.get('result') or [])


def _window_seconds(window: str) -> int:
    if window == '1h':
        return 3600
    if window == '24h':
        return 86400
    if window == '7d':
        return 604800
    raise ValueError(f'unsupported window: {window}')
