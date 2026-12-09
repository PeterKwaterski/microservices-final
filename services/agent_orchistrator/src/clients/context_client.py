import logging

import httpx2
from pydantic import ValidationError

from config import CONTEXT_SERVICE_URL, TIMEOUT
from middleware.internal_auth import CallerContext
from schemas.context import ContextQueryRequest, ContextQueryResponse

logger = logging.getLogger(__name__)


class ContextClientError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def client_timeout() -> httpx2.Timeout:
    seconds = float(TIMEOUT) if TIMEOUT else 30.0
    return httpx2.Timeout(seconds)


def outbound_headers(caller: CallerContext) -> dict[str, str]:
    headers: dict[str, str] = {'X-User-Id': caller.user_id}
    if caller.email:
        headers['X-User-Email'] = caller.email
    if caller.authorization:
        headers['Authorization'] = caller.authorization
    return headers


async def query_context(
    caller: CallerContext,
    query_text: str,
    *,
    limit: int = 8,
    fact_types: list[str] | None = None,
) -> ContextQueryResponse:
    if not CONTEXT_SERVICE_URL:
        logger.warning('CONTEXT_SERVICE_URL not configured; returning empty context')
        return ContextQueryResponse()
    body = ContextQueryRequest(
        user_id=caller.user_id,
        query_text=query_text,
        limit=limit,
        fact_types=fact_types,
    )
    try:
        async with httpx2.AsyncClient(
            base_url=CONTEXT_SERVICE_URL,
            timeout=client_timeout(),
        ) as client:
            response = await client.post(
                '/internal/context/query',
                json=body.model_dump(mode='json'),
                headers=outbound_headers(caller),
            )
            response.raise_for_status()
    except httpx2.HTTPStatusError as e:
        detail = e.response.text
        raise ContextClientError(f'Context service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise ContextClientError('Context service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        logger.warning('context service unavailable: %s', e)
        return ContextQueryResponse()
    try:
        return ContextQueryResponse.model_validate(response.json())
    except ValidationError as e:
        raise ContextClientError('Invalid response from context service', status_code=502) from e


async def list_facts(
    caller: CallerContext,
    *,
    page: int = 1,
    page_size: int = 50,
) -> dict:
    if not CONTEXT_SERVICE_URL:
        return {'items': [], 'total': 0, 'page': page, 'page_size': page_size}
    try:
        async with httpx2.AsyncClient(
            base_url=CONTEXT_SERVICE_URL,
            timeout=client_timeout(),
        ) as client:
            response = await client.get(
                '/internal/context/facts',
                params={'page': page, 'page_size': page_size, 'user_id': caller.user_id},
                headers=outbound_headers(caller),
            )
            response.raise_for_status()
            return response.json()
    except httpx2.HTTPError as e:
        raise ContextClientError(str(e), 502) from e


async def deactivate_fact(caller: CallerContext, fact_id) -> None:
    if not CONTEXT_SERVICE_URL:
        return
    async with httpx2.AsyncClient(
        base_url=CONTEXT_SERVICE_URL,
        timeout=client_timeout(),
    ) as client:
        response = await client.post(
            f'/internal/context/facts/{fact_id}/deactivate',
            json={'user_id': caller.user_id},
            headers=outbound_headers(caller),
        )
        if response.status_code >= 400:
            raise ContextClientError(response.text or 'deactivate failed', response.status_code)
