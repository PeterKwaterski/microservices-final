from fastapi import APIRouter, Body, Depends, HTTPException

from config import CONNECTION_SERVICE_URL, GITHUB_SERVICE_URL, TIMEOUT
from middleware.authentication import get_current_user
from schemas.emails import UserContext
from services.email_gateway import outbound_headers
from clients.http_pool import pooled_client

router = APIRouter(dependencies=[Depends(get_current_user)])


async def _proxy(user: UserContext, base_url: str, method: str, path: str, **kwargs):
    headers = outbound_headers(user)
    async with pooled_client(base_url=base_url, timeout=float(TIMEOUT or 30)) as client:
        r = await client.request(method, path, headers=headers, **kwargs)
        if r.status_code >= 400:
            raise HTTPException(status_code=r.status_code, detail=r.text)
        return r.json()


@router.get('/github/issues')
async def list_issues(user: UserContext = Depends(get_current_user)):
    headers = outbound_headers(user)
    async with pooled_client(base_url=GITHUB_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.get('/github/issues', headers=headers)
        r.raise_for_status()
        return r.json()


@router.put('/connections/github/repos')
async def set_github_repos(
    body: dict = Body(...),
    user: UserContext = Depends(get_current_user),
):
    return await _proxy(user, CONNECTION_SERVICE_URL, 'PUT', '/connections/github/repos', json=body)


@router.get('/github/repos/browse')
async def browse_github_repos(
    q: str = '',
    user: UserContext = Depends(get_current_user),
):
    return await _proxy(user, GITHUB_SERVICE_URL, 'GET', '/github/repos/browse', params={'q': q})


@router.get('/connections/github/repos')
async def get_github_repos(user: UserContext = Depends(get_current_user)):
    return await _proxy(user, CONNECTION_SERVICE_URL, 'GET', '/connections/github/repos')
