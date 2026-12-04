from collections.abc import AsyncIterator
from datetime import datetime

from providers.base import TokenUpdate
from providers.google.client import GmailClient, build_mime_message
from providers.google.mapper import gmail_message_to_ingested
from providers.types import (
    IngestedMessage,
    ProviderCapabilities,
    SendMessageRequest,
    SendMessageResult,
)
class GoogleMailProvider:
    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities()

    async def apply_token_refresh(
        self,
        client: GmailClient,
        on_token_update: TokenUpdate,
    ) -> GmailClient:
        token, expiry, new_refresh = await client.refresh_if_needed()
        if token:
            await on_token_update(
                access_token=token,
                access_token_expires_at=expiry,
                refresh_token=new_refresh,
            )
        return client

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
        del mailbox_email, access_token_expires_at
        client = GmailClient.from_tokens(refresh_token, access_token)
        client = await self.apply_token_refresh(client, on_token_update)

        seen_message_ids: set[str] = set()
        count = 0
        labels = await client.list_labels()
        for label_id, label_name in labels:
            page_token: str | None = None
            while True:
                listing = await client.list_message_ids(label_id, page_token)
                for item in listing.get('messages', []) or []:
                    message_id = item['id']
                    if message_id in seen_message_ids:
                        continue
                    seen_message_ids.add(message_id)
                    resource = await client.get_message(message_id)
                    yield gmail_message_to_ingested(resource, folder=label_name)
                    count += 1
                    if max_messages is not None and count >= max_messages:
                        return
                page_token = listing.get('nextPageToken')
                if not page_token:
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
        del mailbox_email, access_token_expires_at
        client = GmailClient.from_tokens(refresh_token, access_token)
        client = await self._apply_token_refresh(client, on_token_update)
        raw = build_mime_message(
            to=message.to,
            cc=message.cc,
            bcc=message.bcc,
            subject=message.subject,
            body_text=message.body_text,
            body_html=message.body_html,
        )
        provider_message_id = await client.send_raw(raw)
        return SendMessageResult(provider_message_id=provider_message_id)