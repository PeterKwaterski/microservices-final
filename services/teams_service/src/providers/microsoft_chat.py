from datetime import UTC, datetime, timedelta

import httpx2
import msal

from config import MICROSOFT_CLIENT_ID, MICROSOFT_CLIENT_SECRET, MICROSOFT_TENANT_ID

GRAPH = 'https://graph.microsoft.com/v1.0'


def _app() -> msal.ConfidentialClientApplication:
    return msal.ConfidentialClientApplication(
        MICROSOFT_CLIENT_ID,
        authority=f'https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}',
        client_credential=MICROSOFT_CLIENT_SECRET,
    )


async def access_token(refresh_token: str) -> str:
    result = _app().acquire_token_by_refresh_token(
        refresh_token,
        scopes=['https://graph.microsoft.com/.default'],
    )
    if 'access_token' not in result:
        raise RuntimeError(result.get('error_description', 'token refresh failed'))
    return result['access_token']


async def list_chats(token: str) -> list[dict]:
    async with httpx2.AsyncClient(timeout=60.0) as client:
        r = await client.get(f'{GRAPH}/me/chats', headers={'Authorization': f'Bearer {token}'})
        r.raise_for_status()
        return r.json().get('value', [])


async def list_messages(token: str, chat_id: str, top: int = 50) -> list[dict]:
    async with httpx2.AsyncClient(timeout=60.0) as client:
        r = await client.get(
            f'{GRAPH}/me/chats/{chat_id}/messages',
            params={'$top': top},
            headers={'Authorization': f'Bearer {token}'},
        )
        r.raise_for_status()
        return r.json().get('value', [])


async def send_message(token: str, chat_id: str, body: str) -> None:
    async with httpx2.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            f'{GRAPH}/me/chats/{chat_id}/messages',
            headers={'Authorization': f'Bearer {token}'},
            json={'body': {'content': body}},
        )
        r.raise_for_status()


async def create_chat_subscription(token: str, notification_url: str, client_state: str) -> dict:
    expiration = (datetime.now(UTC) + timedelta(hours=48)).strftime('%Y-%m-%dT%H:%M:%S.0000000Z')
    payload = {
        'changeType': 'created,updated',
        'notificationUrl': notification_url,
        'resource': '/me/chats/getAllMessages',
        'expirationDateTime': expiration,
        'clientState': client_state,
    }
    async with httpx2.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            f'{GRAPH}/subscriptions',
            headers={'Authorization': f'Bearer {token}'},
            json=payload,
        )
        r.raise_for_status()
        return r.json()