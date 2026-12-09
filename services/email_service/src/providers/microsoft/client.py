from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2
import msal

from config import MICROSOFT_CLIENT_ID, MICROSOFT_CLIENT_SECRET, MICROSOFT_TENANT_ID
from providers.errors import ProviderAuthError, ProviderError, ProviderRateLimitError

GRAPH_BASE = 'https://graph.microsoft.com/v1.0'
GRAPH_SCOPES = ['https://graph.microsoft.com/Mail.ReadWrite', 'https://graph.microsoft.com/User.Read']


class GraphClient:
    def __init__(self, access_token: str) -> None:
        self._access_token = access_token

    @staticmethod
    def authority() -> str:
        return f'https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}'

    @classmethod
    def acquire_token_from_refresh(cls, refresh_token: str) -> tuple[str, datetime | None, str | None]:
        if not MICROSOFT_CLIENT_ID or not MICROSOFT_CLIENT_SECRET:
            raise ProviderError('Microsoft OAuth client credentials are not configured')
        app = msal.ConfidentialClientApplication(
            MICROSOFT_CLIENT_ID,
            authority=cls.authority(),
            client_credential=MICROSOFT_CLIENT_SECRET,
        )
        result = app.acquire_token_by_refresh_token(refresh_token, scopes=GRAPH_SCOPES)
        if 'access_token' not in result:
            raise ProviderAuthError(result.get('error_description') or 'Microsoft token refresh failed')
        expires_in = result.get('expires_in')
        expiry = None
        if expires_in is not None:
            expiry = datetime.now(UTC) + timedelta(seconds=int(expires_in))
        new_refresh = result.get('refresh_token')
        return result['access_token'], expiry, new_refresh

    def headers(self) -> dict[str, str]:
        return {'Authorization': f'Bearer {self._access_token}'}

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json: dict | None = None,
    ) -> dict | list | None:
        url = path if path.startswith('http') else f'{GRAPH_BASE}{path}'
        timeout = httpx2.Timeout(60.0)
        async with httpx2.AsyncClient(timeout=timeout) as client:
            response = await client.request(method, url, headers=self.headers(), params=params, json=json)
        if response.status_code in {401, 403}:
            raise ProviderAuthError(response.text)
        if response.status_code == 429:
            raise ProviderRateLimitError(response.text)
        if response.status_code >= 400:
            raise ProviderError(response.text, retryable=response.status_code >= 500)
        if response.status_code == 204:
            return None
        return response.json()

    async def list_mail_folders(self) -> list[dict]:
        folders: list[dict] = []

        async def _walk(path: str) -> None:
            data = await self.request('GET', path)
            if not isinstance(data, dict):
                return
            for item in data.get('value', []) or []:
                folders.append(item)
                child_count = item.get('childFolderCount') or 0
                if child_count:
                    await _walk(f"/me/mailFolders/{item['id']}/childFolders")

        await _walk('/me/mailFolders')
        return folders

    async def list_messages_page(self, folder_id: str, url: str | None = None) -> dict:
        if url:
            data = await self.request('GET', url)
        else:
            data = await self.request(
                'GET',
                f'/me/mailFolders/{folder_id}/messages',
                params={'$top': '50'},
            )
        return data if isinstance(data, dict) else {}

    async def get_message(self, message_id: str) -> dict:
        data = await self.request('GET', f'/me/messages/{message_id}')
        return data if isinstance(data, dict) else {}

    async def send_mail(self, payload: dict[str, Any]) -> None:
        await self.request('POST', '/me/sendMail', json=payload)

    async def create_mail_subscription(
        self,
        *,
        notification_url: str,
        client_state: str,
        expiration_datetime: str,
    ) -> dict:
        payload = {
            'changeType': 'created,updated,deleted',
            'notificationUrl': notification_url,
            'resource': 'me/messages',
            'expirationDateTime': expiration_datetime,
            'clientState': client_state,
        }
        data = await self.request('POST', '/subscriptions', json=payload)
        return data if isinstance(data, dict) else {}

    async def renew_subscription(self, subscription_id: str, expiration_datetime: str) -> dict:
        payload = {'expirationDateTime': expiration_datetime}
        data = await self.request('PATCH', f'/subscriptions/{subscription_id}', json=payload)
        return data if isinstance(data, dict) else {}

    async def delete_subscription(self, subscription_id: str) -> None:
        await self.request('DELETE', f'/subscriptions/{subscription_id}')

    async def messages_delta(self, delta_link: str | None = None) -> dict:
        path = delta_link if delta_link else '/me/messages/delta'
        if delta_link and delta_link.startswith('http'):
            data = await self.request('GET', delta_link)
        else:
            data = await self.request('GET', path)
        return data if isinstance(data, dict) else {}

    async def create_reply_draft(self, message_id: str) -> dict:
        data = await self.request('POST', f'/me/messages/{message_id}/createReply')
        return data if isinstance(data, dict) else {}

    async def update_message(self, message_id: str, payload: dict[str, Any]) -> dict:
        data = await self.request('PATCH', f'/me/messages/{message_id}', json=payload)
        return data if isinstance(data, dict) else {}

    async def send_message_by_id(self, message_id: str) -> None:
        await self.request('POST', f'/me/messages/{message_id}/send')

    async def create_mail_folder(self, display_name: str, parent_folder_id: str | None = None) -> dict:
        path = (
            f'/me/mailFolders/{parent_folder_id}/childFolders'
            if parent_folder_id
            else '/me/mailFolders'
        )
        data = await self.request('POST', path, json={'displayName': display_name})
        return data if isinstance(data, dict) else {}

    async def ensure_mail_folder(self, display_name: str) -> str:
        for folder in await self.list_mail_folders():
            if folder.get('displayName') == display_name:
                folder_id = folder.get('id')
                if folder_id:
                    return folder_id
        created = await self.create_mail_folder(display_name)
        folder_id = created.get('id')
        if not folder_id:
            raise ProviderError(f'Failed to create mail folder {display_name}')
        return folder_id

    async def deleted_items_folder_id(self) -> str | None:
        data = await self.request('GET', '/me/mailFolders/deleteditems')
        return data.get('id') if isinstance(data, dict) else None

    async def move_message_to_folder(self, message_id: str, destination_folder_id: str) -> None:
        await self.request(
            'POST',
            f'/me/messages/{message_id}/move',
            json={'destinationId': destination_folder_id},
        )

    async def list_recent_messages(self, *, top: int, url: str | None = None) -> dict:
        if url:
            data = await self.request('GET', url)
            return data if isinstance(data, dict) else {}
        data = await self.request(
            'GET',
            '/me/messages',
            params={'$top': str(min(max(top, 1), 500)), '$orderby': 'receivedDateTime desc'},
        )
        return data if isinstance(data, dict) else {}

    async def list_recent_sent_messages(self, *, top: int = 5) -> list[dict]:
        data = await self.request(
            'GET',
            '/me/mailFolders/sentitems/messages',
            params={'$top': str(top), '$orderby': 'sentDateTime desc'},
        )
        if not isinstance(data, dict):
            return []
        return list(data.get('value', []) or [])
