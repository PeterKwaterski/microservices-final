import httpx2
from pydantic import BaseModel

from config import CONNECTION_SERVICE_URL, INTERNAL_SERVICE_SECRET


class TokenBundle(BaseModel):
    provider: str
    account_key: str
    refresh_token: str
    access_token: str | None
    access_token_expires_at: str | None
    capabilities: list[str]


async def fetch_token_bundle(user_id: str, account_key: str) -> TokenBundle | None:
    if not CONNECTION_SERVICE_URL or not INTERNAL_SERVICE_SECRET:
        return None
    async with httpx2.AsyncClient(base_url=CONNECTION_SERVICE_URL, timeout=30.0) as client:
        response = await client.get(
            '/internal/connections/token',
            params={'user_id': user_id, 'account_key': account_key},
            headers={
                'X-Service-Id': 'email-service',
                'X-Internal-Secret': INTERNAL_SERVICE_SECRET,
            },
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return TokenBundle.model_validate(response.json())
