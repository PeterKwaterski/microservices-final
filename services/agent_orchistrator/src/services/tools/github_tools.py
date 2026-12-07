import os
from typing import Any

import httpx2

from middleware.internal_auth import CallerContext
from services.tools.execution_context import ExecutionContext

GITHUB_SERVICE_URL = os.getenv('GITHUB_SERVICE_URL', 'http://localhost:8007')


def _headers(caller: CallerContext) -> dict[str, str]:
    h = {'X-User-Id': caller.user_id}
    if caller.email:
        h['X-User-Email'] = caller.email
    return h


async def tool_create_issue(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=60.0) as client:
        r = await client.post('/github/issues', json=inputs, headers=_headers(ctx.caller))
        r.raise_for_status()
        return r.json()


async def tool_list_issues(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=60.0) as client:
        r = await client.get('/github/issues', params=inputs, headers=_headers(ctx.caller))
        r.raise_for_status()
        return {'items': r.json().get('items', [])}


async def tool_aggregate_stats(ctx: ExecutionContext, inputs: dict[str, Any]) -> dict[str, Any]:
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=30.0) as client:
        r = await client.get('/github/stats', headers=_headers(ctx.caller))
        r.raise_for_status()
        return r.json()


GITHUB_TOOLS = {
    'github.create_issue': tool_create_issue,
    'github.list_issues': tool_list_issues,
    'github.aggregate_stats': tool_aggregate_stats,
}