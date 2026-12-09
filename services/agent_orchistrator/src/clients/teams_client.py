from uuid import UUID

import httpx2
from pydantic import BaseModel

from config import TEAMS_SERVICE_URL, TIMEOUT
from middleware.internal_auth import CallerContext


class TeamsClientError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        self.message = message
        self.status_code = status_code


class TeamsMessage(BaseModel):
    message_id: str
    chat_id: str
    provider_message_id: str
    from_address: str | None
    body_text: str
    agent_status: str


def headers(caller: CallerContext) -> dict[str, str]:
    h = {'X-User-Id': caller.user_id}
    if caller.email:
        h['X-User-Email'] = caller.email
    return h


async def get_message(caller: CallerContext, message_id: UUID) -> TeamsMessage:
    async with httpx2.AsyncClient(base_url=TEAMS_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.get(f'/teams/messages/{message_id}', headers=headers(caller))
        if r.status_code >= 400:
            raise TeamsClientError(r.text, r.status_code)
        data = r.json()
        return TeamsMessage.model_validate(data)


async def list_chat_messages(caller: CallerContext, chat_id: str, limit: int = 20) -> list[dict]:
    """Most recent messages in a chat, oldest first."""
    async with httpx2.AsyncClient(base_url=TEAMS_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.get(
            '/teams/messages',
            params={'page': 1, 'page_size': limit, 'chat_id': chat_id},
            headers=headers(caller),
        )
        if r.status_code >= 400:
            raise TeamsClientError(r.text, r.status_code)
        return list(reversed(r.json().get('items', [])))


async def set_agent_status(caller: CallerContext, message_id: UUID, status: str) -> None:
    async with httpx2.AsyncClient(base_url=TEAMS_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.post(
            f'/teams/messages/{message_id}/agent-status',
            json={'status': status},
            headers=headers(caller),
        )
        if r.status_code >= 400:
            raise TeamsClientError(r.text, r.status_code)


async def aggregate_stats(caller: CallerContext) -> dict:
    async with httpx2.AsyncClient(base_url=TEAMS_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        needs = await client.get(
            '/teams/messages',
            params={'page': 1, 'page_size': 1, 'agent_status': 'needs_attention'},
            headers=headers(caller),
        )
        draft = await client.get(
            '/teams/messages',
            params={'page': 1, 'page_size': 1, 'agent_status': 'draft_ready'},
            headers=headers(caller),
        )
        needs.raise_for_status()
        draft.raise_for_status()
        return {
            'needs_attention': needs.json().get('total', 0),
            'draft_ready': draft.json().get('total', 0),
        }
