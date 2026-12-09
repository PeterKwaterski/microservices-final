from fastapi import HTTPException

from clients.orchestrator_client import OrchestratorClientError, request
from schemas.emails import UserContext
from services.email_gateway import outbound_headers


def status_map(code: int) -> int:
    if code in {400, 401, 403, 404, 409}:
        return code
    return 502


async def proxy_json(
    user: UserContext,
    method: str,
    path: str,
    *,
    json: dict | None = None,
    params: dict | None = None,
) -> dict | list:
    headers = outbound_headers(user)
    try:
        response = await request(method, path, headers=headers, json=json, params=params)
        if not response.content:
            return {}
        return response.json()
    except OrchestratorClientError as e:
        raise HTTPException(status_code=status_map(e.status_code), detail=e.message) from e


async def proxy_empty(
    user: UserContext, method: str, path: str, *, json: dict | None = None
) -> None:
    headers = outbound_headers(user)
    try:
        await request(method, path, headers=headers, json=json)
    except OrchestratorClientError as e:
        raise HTTPException(status_code=status_map(e.status_code), detail=e.message) from e
