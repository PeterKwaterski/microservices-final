import re
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

from providers.base import TokenUpdate
from providers.microsoft.client import GraphClient
from providers.microsoft.mapper import graph_message_to_ingested
from providers.types import (
    TRASH_FOLDER,
    IngestedMessage,
    LiveSyncRegistration,
    MailboxCatchUpResult,
    MoveMessageResult,
    ProviderCapabilities,
    SendMessageRequest,
    SendMessageResult,
    WebhookProcessResult,
)

MESSAGE_ID_RE = re.compile(r"Messages\('([^']+)'\)", re.IGNORECASE)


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
        if max_messages is not None:
            remaining = max_messages
            next_url: str | None = None
            folder_names_by_id: dict[str, str] | None = None
            while remaining > 0:
                page = await client.list_recent_messages(top=remaining, url=next_url)
                batch = page.get('value', []) or []
                if not batch:
                    return
                for item in batch:
                    message_id = item.get('id')
                    if not message_id:
                        continue
                    detail = await client.get_message(message_id)
                    folder_name = 'Inbox'
                    parent_id = detail.get('parentFolderId')
                    if parent_id:
                        if folder_names_by_id is None:
                            folders = await client.list_mail_folders()
                            folder_names_by_id = {
                                f['id']: f.get('displayName', 'Inbox')
                                for f in folders
                                if f.get('id')
                            }
                        folder_name = folder_names_by_id.get(parent_id, 'Inbox')
                    yield graph_message_to_ingested(detail, folder=folder_name)
                    remaining -= 1
                    if remaining <= 0:
                        return
                next_url = page.get('@odata.nextLink')
                if not next_url:
                    return
            return

        count = 0
        seen_message_ids: set[str] = set()
        folders = await client.list_mail_folders()
        for folder in folders:
            folder_id = folder.get('id')
            folder_name = folder.get('displayName')
            if not folder_id:
                continue
            next_url = None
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
        graph_message = {
            'subject': message.subject,
            'body': {'contentType': content_type, 'content': body_content},
            'toRecipients': split_addresses(message.to),
            'ccRecipients': split_addresses(message.cc),
            'bccRecipients': split_addresses(message.bcc),
        }
        provider_message_id: str | None = None
        if message.reply_provider_message_id:
            draft = await client.create_reply_draft(message.reply_provider_message_id)
            draft_id = draft.get('id')
            if draft_id:
                await client.update_message(draft_id, graph_message)
                await client.send_message_by_id(draft_id)
                provider_message_id = draft_id
        else:
            await client.send_mail({'message': graph_message, 'saveToSentItems': True})
            recent = await client.list_recent_sent_messages(top=3)
            subject = message.subject.strip().lower()
            for item in recent:
                item_subject = (item.get('subject') or '').strip().lower()
                if item_subject == subject:
                    provider_message_id = item.get('id')
                    break

        if not provider_message_id:
            raise ValueError('Could not resolve sent message id from Microsoft Graph')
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
        del mailbox_email, remove_from_inbox
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        folder_id = await client.ensure_mail_folder(target_folder_name)
        await client.move_message_to_folder(provider_message_id, folder_id)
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
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        # "deleteditems" is Graph's well-known name for the Deleted Items folder.
        await client.move_message_to_folder(provider_message_id, 'deleteditems')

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
        del mailbox_email
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        expiration = datetime.now(UTC) + timedelta(hours=48)
        expiration_str = expiration.strftime('%Y-%m-%dT%H:%M:%S.000Z')
        sub = await client.create_mail_subscription(
            notification_url=webhook_notification_url,
            client_state=client_state,
            expiration_datetime=expiration_str,
        )
        return LiveSyncRegistration(
            graph_subscription_id=sub.get('id'),
            graph_client_state=client_state,
            subscription_expires_at=expiration,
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
        if not graph_subscription_id:
            return await self.register_live_sync(
                mailbox_email=mailbox_email,
                refresh_token=refresh_token,
                access_token=access_token,
                access_token_expires_at=access_token_expires_at,
                on_token_update=on_token_update,
                webhook_notification_url=webhook_notification_url,
                client_state=client_state,
            )
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        expiration = datetime.now(UTC) + timedelta(hours=48)
        expiration_str = expiration.strftime('%Y-%m-%dT%H:%M:%S.000Z')
        sub = await client.renew_subscription(graph_subscription_id, expiration_str)
        return LiveSyncRegistration(
            graph_subscription_id=sub.get('id') or graph_subscription_id,
            graph_client_state=client_state,
            subscription_expires_at=expiration,
        )

    async def process_webhook(self, payload: dict) -> WebhookProcessResult:
        message_ids: list[str] = []
        deleted_message_ids: list[str] = []
        for item in payload.get('value', []) or []:
            change_type = (item.get('changeType') or 'created').lower()
            resource = item.get('resource') or ''
            match = MESSAGE_ID_RE.search(resource)
            message_id = match.group(1) if match else (resource.rsplit('/', 1)[-1] if resource else None)
            if not message_id:
                continue
            if change_type == 'deleted':
                deleted_message_ids.append(message_id)
            else:
                message_ids.append(message_id)
        return WebhookProcessResult(
            message_ids=message_ids,
            deleted_message_ids=deleted_message_ids,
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
        del mailbox_email
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        detail = await client.get_message(message_id)
        if folder is None and detail.get('parentFolderId'):
            if detail['parentFolderId'] == await client.deleted_items_folder_id():
                folder = TRASH_FOLDER
        return graph_message_to_ingested(detail, folder=folder or 'INBOX')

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
        del mailbox_email, refresh_token, access_token, access_token_expires_at, on_token_update, start_history_id
        return WebhookProcessResult(), None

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
        del mailbox_email, gmail_history_id
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        message_ids: list[str] = []
        deleted_message_ids: list[str] = []
        next_link: str | None = graph_delta_link
        final_delta_link: str | None = graph_delta_link
        while True:
            page = await client.messages_delta(next_link)
            for item in page.get('value', []) or []:
                if item.get('@removed') is not None or item.get('reason') == 'deleted':
                    mid = item.get('id')
                    if mid:
                        deleted_message_ids.append(mid)
                    continue
                mid = item.get('id')
                if mid:
                    message_ids.append(mid)
            next_link = page.get('@odata.nextLink')
            delta_token = page.get('@odata.deltaLink')
            if delta_token:
                final_delta_link = delta_token
            if not next_link:
                break
        return MailboxCatchUpResult(
            message_ids=message_ids,
            deleted_message_ids=deleted_message_ids,
            graph_delta_link=final_delta_link,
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
        if not graph_subscription_id:
            return
        client = await self.client_with_refresh(
            refresh_token, access_token, access_token_expires_at, on_token_update
        )
        try:
            await client.delete_subscription(graph_subscription_id)
        except Exception:
            pass
