import base64
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from config import GOOGLE_PUBSUB_TOPIC
from providers.base import TokenUpdate
from providers.google.client import GmailClient, build_mime_message
from providers.google.mapper import gmail_message_to_ingested
from providers.types import (
    IngestedMessage,
    LiveSyncRegistration,
    ProviderCapabilities,
    SendMessageRequest,
    SendMessageResult,
    WebhookProcessResult,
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
        client = await self.apply_token_refresh(client, on_token_update)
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

    async def register_live_sync(
        self,
        *,
        mailbox_email: str,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        webhook_notification_url: str,
        client_state: str,
    ) -> LiveSyncRegistration:
        del mailbox_email, webhook_notification_url, client_state
        if not GOOGLE_PUBSUB_TOPIC:
            raise ValueError('GOOGLE_PUBSUB_TOPIC is not configured')
        client = GmailClient.from_tokens(refresh_token, access_token)
        client = await self.apply_token_refresh(client, on_token_update)
        watch = await client.watch_mailbox(GOOGLE_PUBSUB_TOPIC)
        history_id = watch.get('historyId')
        expiration_ms = watch.get('expiration')
        watch_expiration = None
        if expiration_ms is not None:
            watch_expiration = datetime.fromtimestamp(int(expiration_ms) / 1000, tz=UTC)
        return LiveSyncRegistration(
            gmail_history_id=str(history_id) if history_id is not None else None,
            watch_expiration=watch_expiration,
            subscription_expires_at=watch_expiration,
        )

    async def renew_live_sync(
        self,
        *,
        mailbox_email: str,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        webhook_notification_url: str,
        client_state: str,
        graph_subscription_id: str | None,
    ) -> LiveSyncRegistration:
        del graph_subscription_id
        return await self.register_live_sync(
            mailbox_email=mailbox_email,
            refresh_token=refresh_token,
            access_token=access_token,
            access_token_expires_at=access_token_expires_at,
            on_token_update=on_token_update,
            webhook_notification_url=webhook_notification_url,
            client_state=client_state,
        )

    async def process_webhook(self, payload: dict) -> WebhookProcessResult:
        message = payload.get('message', {})
        data_b64 = message.get('data')
        if not data_b64:
            return WebhookProcessResult()
        padded = data_b64 + '=' * (-len(data_b64) % 4)
        decoded = json.loads(base64.b64decode(padded).decode('utf-8'))
        history_id = decoded.get('historyId')
        return WebhookProcessResult(message_ids=[], gmail_history_id=str(history_id) if history_id else None)

    async def sync_gmail_history(
        self,
        *,
        mailbox_email: str,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        start_history_id: str,
    ) -> tuple[WebhookProcessResult, str | None]:
        del mailbox_email, access_token_expires_at
        client = GmailClient.from_tokens(refresh_token, access_token)
        client = await self.apply_token_refresh(client, on_token_update)
        history = await client.list_history(start_history_id)
        message_ids: list[str] = []
        for record in history.get('history', []) or []:
            for added in record.get('messagesAdded', []) or []:
                msg = added.get('message', {})
                message_id = msg.get('id')
                if message_id:
                    message_ids.append(message_id)
        new_history_id = history.get('historyId')
        return (
            WebhookProcessResult(message_ids=message_ids, gmail_history_id=str(new_history_id) if new_history_id else None),
            str(new_history_id) if new_history_id is not None else start_history_id,
        )

    async def fetch_message_as_ingested(
        self,
        *,
        mailbox_email: str,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        message_id: str,
        folder: str | None = None,
    ) -> IngestedMessage:
        del mailbox_email, access_token_expires_at
        client = GmailClient.from_tokens(refresh_token, access_token)
        client = await self.apply_token_refresh(client, on_token_update)
        resource = await client.get_message(message_id)
        return gmail_message_to_ingested(resource, folder=folder or 'INBOX')