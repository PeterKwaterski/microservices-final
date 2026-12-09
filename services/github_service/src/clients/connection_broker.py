import httpx2
from pydantic import BaseModel

from config import CONNECTION_SERVICE_URL, INTERNAL_SERVICE_SECRET


class TokenBundle(BaseModel):
    refresh_token: str
    access_token: str | None
    account_key: str


async def fetch_tokens(user_id: str) -> TokenBundle:
    async with httpx2.AsyncClient(base_url=CONNECTION_SERVICE_URL, timeout=30.0) as client:
        r = await client.get('/connections', headers={'X-User-Id': user_id})
        r.raise_for_status()
        items = r.json().get('items', [])
        gh = next((i for i in items if i.get('provider') == 'github'), None)
        if not gh:
            raise RuntimeError('no github connection')
        account_key = gh.get('account_key')
        tr = await client.get(
            '/internal/connections/token',
            params={'user_id': user_id, 'account_key': account_key},
            headers={'X-Service-Id': 'github-service', 'X-Internal-Secret': INTERNAL_SERVICE_SECRET},
        )
        tr.raise_for_status()
        data = tr.json()
        return TokenBundle(
            refresh_token=data['refresh_token'],
            access_token=data.get('access_token'),
            account_key=account_key,
        )


async def list_user_ids_for_repo(owner: str, repo: str) -> list[str]:
    async with httpx2.AsyncClient(base_url=CONNECTION_SERVICE_URL, timeout=30.0) as client:
        r = await client.get(
            '/internal/github/repo-users',
            params={'owner': owner, 'repo': repo},
            headers={'X-Service-Id': 'github-service', 'X-Internal-Secret': INTERNAL_SERVICE_SECRET},
        )
        r.raise_for_status()
        return r.json().get('user_ids', [])


async def list_poll_targets() -> list[dict]:
    async with httpx2.AsyncClient(base_url=CONNECTION_SERVICE_URL, timeout=30.0) as client:
        r = await client.get(
            '/internal/github/grant-targets',
            headers={'X-Service-Id': 'github-service', 'X-Internal-Secret': INTERNAL_SERVICE_SECRET},
        )
        r.raise_for_status()
        return r.json().get('items', [])


async def list_granted_repos(user_id: str) -> list[dict]:
    async with httpx2.AsyncClient(base_url=CONNECTION_SERVICE_URL, timeout=30.0) as client:
        r = await client.get('/connections/github/repos', headers={'X-User-Id': user_id})
        if r.status_code == 404:
            return []
        r.raise_for_status()
        return r.json().get('items', [])
