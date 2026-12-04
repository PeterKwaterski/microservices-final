from collections.abc import AsyncIterator
from datetime import datetime
from uuid import uuid4

from providers.base import TokenUpdate
from providers.microsoft.client import GraphClient
from providers.microsoft.mapper import graph_message_to_ingested
from providers.types import (
    IngestedMessage,
    ProviderCapabilities,
    SendMessageRequest,
    SendMessageResult,
)


def split_addresses(value: str | None) -> list[dict]:
    if not value:
        return []
    parts = [part.strip() for part in value.split(',') if part.strip()]
    return [{'emailAddress': {'address': part}} for part in parts]


class MicrosoftMailProvider:
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities()

    async def client_with_refresh(
        self,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
    ) -> GraphClient:
        del access_token_expires_at
        token = access_token
        new_refresh: str | None = None
        expiry: datetime | None = None
        if not token:
            token, expiry, new_refresh = GraphClient.acquire_token_from_refresh(refresh_token)
            await on_token_update(
                access_token=token,
                access_token_expires_at=expiry,
                refresh_token=new_refresh,
            )
        return GraphClient(token)

    async def backfill_mailbox(
        self,
        *,
        mailbox_email: str,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        max_messages: int | None,
    ) -> AsyncIterator[IngestedMessage]:
        del mailbox_email
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        count = 0
        seen_message_ids: set[str] = set()
        folders = await client.list_mail_folders()
        for folder in folders:
            folder_id = folder.get('id')
            folder_name = folder.get('displayName')
            if not folder_id:
                continue
            next_url: str | None = None
            while True:
                page = await client.list_messages_page(folder_id, next_url)
                for item in page.get('value', []) or []:
                    message_id = item.get('id')
                    if not message_id or message_id in seen_message_ids:
                        continue
                    seen_message_ids.add(message_id)
                    detail = await client.get_message(message_id)
                    yield graph_message_to_ingested(detail, folder=folder_name)
                    count += 1
                    if max_messages is not None and count >= max_messages:
                        return
                next_url = page.get('@odata.nextLink')
                if not next_url:
                    break

    async def send_message(
        self,
        *,
        mailbox_email: str,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        message: SendMessageRequest,
    ) -> SendMessageResult:
        del mailbox_email
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        body_content = message.body_html or message.body_text
        content_type = 'HTML' if message.body_html else 'Text'
        payload = {
            'message': {
                'subject': message.subject,
                'body': {'contentType': content_type, 'content': body_content},
                'toRecipients': split_addresses(message.to),
                'ccRecipients': split_addresses(message.cc),
                'bccRecipients': split_addresses(message.bcc),
            },
            'saveToSentItems': True,
        }
        await client.send_mail(payload)
        return SendMessageResult(provider_message_id=str(uuid4()))