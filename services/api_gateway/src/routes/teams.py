from fastapi import APIRouter, Depends, HTTPException

from config import TEAMS_SERVICE_URL, TIMEOUT
from middleware.authentication import get_current_user
from schemas.emails import UserContext
from services.email_gateway import outbound_headers
from clients.http_pool import pooled_client

router = APIRouter(dependencies=[Depends(get_current_user)])


async def proxy_teams(user: UserContext, method: str, path: str, **kwargs):
    headers = outbound_headers(user)
    async with pooled_client(base_url=TEAMS_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.request(method, path, headers=headers, **kwargs)
        if r.status_code >= 400:
            raise HTTPException(status_code=r.status_code, detail=r.text)
        if not r.content:
            return None
        return r.json()


@router.get('/teams/chats')
async def teams_chats(user: UserContext = Depends(get_current_user)):
    return await proxy_teams(user, 'GET', '/teams/chats')


@router.get('/teams/messages')
async def teams_messages(
    page: int = 1,
    page_size: int = 30,
    chat_id: str | None = None,
    agent_status: str | None = None,
    user: UserContext = Depends(get_current_user),
):
    params = {'page': page, 'page_size': page_size}
    if chat_id:
        params['chat_id'] = chat_id
    if agent_status:
        params['agent_status'] = agent_status
    return await proxy_teams(user, 'GET', '/teams/messages', params=params)
