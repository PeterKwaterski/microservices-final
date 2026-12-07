import httpx2
from fastapi import APIRouter, Body, Depends, HTTPException

from config import TIMEOUT
from middleware.authentication import get_current_user
from schemas.emails import UserContext
from services.email_gateway import outbound_headers

GITHUB_SERVICE_URL = __import__('os').getenv('GITHUB_SERVICE_URL', 'http://localhost:8007')
CONNECTION_SERVICE_URL = __import__('os').getenv('CONNECTION_SERVICE_URL', 'http://localhost:8004')

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get('/github/issues')
async def list_issues(user: UserContext = Depends(get_current_user)):
    headers = outbound_headers(user)
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.get('/github/issues', headers=headers)
        r.raise_for_status()
        return r.json()


@router.put('/connections/github/repos')
async def set_github_repos(
    body: dict = Body(...),
    user: UserContext = Depends(get_current_user),
):
    headers = outbound_headers(user)
    async with httpx2.AsyncClient(base_url=CONNECTION_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.put('/connections/github/repos', json=body, headers=headers)
        if r.status_code >= 400:
            raise HTTPException(status_code=r.status_code, detail=r.text)
        return r.json()


@router.get('/github/repos/browse')
async def browse_github_repos(
    q: str = '',
    user: UserContext = Depends(get_current_user),
):
    headers = outbound_headers(user)
    async with httpx2.AsyncClient(base_url=GITHUB_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.get('/github/repos/browse', params={'q': q}, headers=headers)
        if r.status_code >= 400:
            raise HTTPException(status_code=r.status_code, detail=r.text)
        return r.json()


@router.get('/connections/github/repos')
async def get_github_repos(user: UserContext = Depends(get_current_user)):
    headers = outbound_headers(user)
    async with httpx2.AsyncClient(base_url=CONNECTION_SERVICE_URL, timeout=float(TIMEOUT or 30)) as client:
        r = await client.get('/connections/github/repos', headers=headers)
        if r.status_code >= 400:
            raise HTTPException(status_code=r.status_code, detail=r.text)
        return r.json()