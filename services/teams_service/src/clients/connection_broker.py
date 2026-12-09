import httpx2
from pydantic import BaseModel

from config import CONNECTION_SERVICE_URL, INTERNAL_SERVICE_SECRET


class TokenBundle(BaseModel):
    refresh_token: str
    access_token: str | None
    account_key: str


async def fetch_tokens(user_id: str, account_key: str) -> TokenBundle:
    async with httpx2.AsyncClient(base_url=CONNECTION_SERVICE_URL, timeout=30.0) as client:
        r = await client.get(
            '/internal/connections/token',
            params={'user_id': user_id, 'account_key': account_key},
            headers={'X-Service-Id': 'teams-service', 'X-Internal-Secret': INTERNAL_SERVICE_SECRET},
        )
        r.raise_for_status()
        data = r.json()
        return TokenBundle(
            refresh_token=data['refresh_token'],
            access_token=data.get('access_token'),
            account_key=data['account_key'],
        )
