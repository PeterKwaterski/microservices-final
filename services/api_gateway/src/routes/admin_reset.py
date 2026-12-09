"""Admin -> "Reset my data": wipe everything the app stores for the signed-in admin.

Used to reset state between demo recordings. Each service deletes the user's rows itself; the
gateway only fans the request out (email first, so mailbox push notifications stop before the
rest is cleared). Provider data (Gmail, Outlook, GitHub) is never touched.
"""

import logging

import httpx2
from fastapi import APIRouter, Depends

from clients.http_pool import pooled_client
from config import (
    AGENT_ORCHESTRATOR_URL,
    CONNECTION_SERVICE_URL,
    CONTEXT_SERVICE_URL,
    EMAIL_SERVICE_URL,
    GITHUB_SERVICE_URL,
    TEAMS_SERVICE_URL,
    USER_ACTION_SECRET,
)
from middleware.authentication import require_admin
from schemas.emails import UserContext

logger = logging.getLogger(__name__)
router = APIRouter(prefix='/admin', tags=['admin'])

RESET_ORDER = [
    ('email', EMAIL_SERVICE_URL),
    ('connections', CONNECTION_SERVICE_URL),
    ('agent', AGENT_ORCHESTRATOR_URL),
    ('memory', CONTEXT_SERVICE_URL),
    ('teams', TEAMS_SERVICE_URL),
    ('github', GITHUB_SERVICE_URL),
]


@router.delete('/me/data')
async def reset_my_data(user: UserContext = Depends(require_admin)) -> dict:
    headers = {'X-User-Id': user.user_id, 'X-User-Action-Token': USER_ACTION_SECRET}
    results: dict[str, dict] = {}
    for name, base_url in RESET_ORDER:
        if not base_url:
            results[name] = {'ok': False, 'error': 'not configured'}
            continue
        try:
            async with pooled_client(base_url=base_url, timeout=httpx2.Timeout(60.0)) as client:
                response = await client.delete('/internal/user-data', headers=headers)
                response.raise_for_status()
                rows = sum((response.json().get('deleted') or {}).values())
                results[name] = {'ok': True, 'rows': rows}
        except Exception as e:  # report per service; one failure shouldn't stop the rest
            logger.exception('reset: %s failed for user=%s', name, user.user_id)
            results[name] = {'ok': False, 'error': str(e)[:200]}
    return {'ok': all(r['ok'] for r in results.values()), 'services': results}
