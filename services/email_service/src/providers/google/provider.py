import base64
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from config import GOOGLE_PUBSUB_TOPIC
from providers.base import TokenUpdate
from providers.google.client import GmailClient, build_mime_message
from providers.google.mapper import gmail_message_to_ingested, infer_gmail_folder_name
from providers.types import (
    IngestedMessage,
    LiveSyncRegistration,
    MailboxCatchUpResult,
    MoveMessageResult,
    ProviderCapabilities,
    SendMessageRequest,
    SendMessageResult,
    WebhookProcessResult,
)

def header_value(resource: dict, name: str) -> str | None:
    for item in resource.get('payload', {}).get('headers', []) or []:
        if (item.get('name') or '').lower() == name.lower():
            return item.get('value')
    return None


def parse_gmail_history_page(history: dict) -> WebhookProcessResult:
    message_ids: set[str] = set()
    deleted_ids: set[str] = set()
    for record in history.get('history', []) or []:
        for added in record.get('messagesAdded', []) or []:
            mid = (added.get('message') or {}).get('id')
            if mid:
                message_ids.add(mid)
        for deleted in record.get('messagesDeleted', []) or []:
            mid = (deleted.get('message') or {}).get('id')
            if mid:
                deleted_ids.add(mid)
        for label_evt in record.get('labelsAdded', []) or []:
            mid = (label_evt.get('message') or {}).get('id')
            if mid:
                message_ids.add(mid)
        for label_evt in record.get('labelsRemoved', []) or []:
            mid = (label_evt.get('message') or {}).get('id')
            if mid:
                message_ids.add(mid)
    new_id = history.get('historyId')
    return WebhookProcessResult(
        message_ids=list(message_ids),
        deleted_message_ids=list(deleted_ids),
        gmail_history_id=str(new_id) if new_id is not None else None,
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

        if max_messages is not None:
            remaining = max_messages
            page_token: str | None = None
            while remaining > 0:
                listing = await client.list_recent_message_ids(remaining, page_token)
                batch = listing.get('messages', []) or []
                if not batch:
                    return
                for item in batch:
                    message_id = item['id']
                    resource = await client.get_message(message_id)
                    folder = await _folder_for_message(client, resource)
                    yield gmail_message_to_ingested(resource, folder=folder)
                    remaining -= 1
                    if remaining <= 0:
                        return
                page_token = listing.get('nextPageToken')
                if not page_token:
                    return
            return

        seen_message_ids: set[str] = set()
        count = 0
        labels = await client.list_labels()
        for label_id, label_name in labels:
            page_token = None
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
        thread_id: str | None = None
        in_reply_to: str | None = None
        references: str | None = None
        if message.reply_provider_message_id:
            original = await client.get_message(message.reply_provider_message_id)
            thread_id = original.get('threadId')
            in_reply_to = header_value(original, 'Message-ID')
            references = header_value(original, 'References')
            if in_reply_to and references:
                references = f'{references} {in_reply_to}'
            elif in_reply_to:
                references = in_reply_to

        raw = build_mime_message(
            to=message.to,
            cc=message.cc,
            bcc=message.bcc,
            subject=message.subject,
            body_text=message.body_text,
            body_html=message.body_html,
            in_reply_to=in_reply_to,
            references=references,
        )
        provider_message_id = await client.send_raw_with_thread(raw, thread_id=thread_id)
        return SendMessageResult(provider_message_id=provider_message_id)

    async def move_message(
        self,
        *,
        mailbox_email: str,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        provider_message_id: str,
        target_folder_name: str,
        remove_from_inbox: bool = False,
    ) -> MoveMessageResult:
        del mailbox_email, access_token_expires_at
        client = GmailClient.from_tokens(refresh_token, access_token)
        client = await self.apply_token_refresh(client, on_token_update)
        label_id = await client.ensure_user_label_id(target_folder_name)
        remove_label_ids: list[str] | None = None
        if remove_from_inbox:
            remove_label_ids = ['INBOX']
        await client.modify_message_labels(
            provider_message_id,
            add_label_ids=[label_id],
            remove_label_ids=remove_label_ids,
        )
        return MoveMessageResult(folder=target_folder_name)

    async def trash_message(
        self,
        *,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        provider_message_id: str,
    ) -> None:
        del access_token_expires_at
        client = GmailClient.from_tokens(refresh_token, access_token)
        client = await self.apply_token_refresh(client, on_token_update)
        await client.trash_message(provider_message_id)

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
        parsed = parse_gmail_history_page(history)
        new_history_id = parsed.gmail_history_id or start_history_id
        return parsed, new_history_id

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
        return gmail_message_to_ingested(
            resource, folder=folder or await _folder_for_message(client, resource)
        )

    async def catch_up_mailbox(
        self,
        *,
        mailbox_email: str,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        gmail_history_id: str | None,
        graph_delta_link: str | None,
    ) -> MailboxCatchUpResult:
        del mailbox_email, graph_delta_link
        if not gmail_history_id:
            return MailboxCatchUpResult()
        result, new_history_id = await self.sync_gmail_history(
            mailbox_email='',
            refresh_token=refresh_token,
            access_token=access_token,
            access_token_expires_at=access_token_expires_at,
            on_token_update=on_token_update,
            start_history_id=gmail_history_id,
        )
        return MailboxCatchUpResult(
            message_ids=result.message_ids,
            deleted_message_ids=result.deleted_message_ids,
            gmail_history_id=new_history_id,
        )

    async def teardown_live_sync(
        self,
        *,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        graph_subscription_id: str | None,
    ) -> None:
        del graph_subscription_id, access_token_expires_at
        client = GmailClient.from_tokens(refresh_token, access_token)
        client = await self.apply_token_refresh(client, on_token_update)
        await client.stop_mailbox_watch()


async def _folder_for_message(client: GmailClient, resource: dict) -> str:
    """Folder for a fetched Gmail message, honouring the agent's Junk/Review labels.
    User labels have opaque ids (Label_123), so names are looked up only when present."""
    label_ids = resource.get('labelIds', []) or []
    label_names: dict[str, str] | None = None
    if any(label_id.startswith('Label_') for label_id in label_ids):
        label_names = dict(await client.list_labels())
    return infer_gmail_folder_name(label_ids, label_names)
