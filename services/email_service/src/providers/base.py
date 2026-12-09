from collections.abc import AsyncIterator
from datetime import datetime
from typing import Protocol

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


class TokenUpdate(Protocol):
    async def __call__(
        self,
        *,
        access_token: str,
        access_token_expires_at: datetime | None,
        refresh_token: str | None = None,
    ) -> None:
        pass


class MailProvider(Protocol):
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
        pass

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
        pass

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
        pass

    async def trash_message(
        self,
        *,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        provider_message_id: str,
    ) -> None:
        """Move a message to the provider's Trash / Deleted Items (recoverable, like Outlook)."""
        raise NotImplementedError

    def capabilities(self) -> ProviderCapabilities:
        pass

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
        pass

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
        pass

    async def process_webhook(self, payload: dict) -> WebhookProcessResult:
        pass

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
        pass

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
        pass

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
        pass

    async def teardown_live_sync(
        self,
        *,
        refresh_token: str,
        access_token: str | None,
        access_token_expires_at: datetime | None,
        on_token_update: TokenUpdate,
        graph_subscription_id: str | None,
    ) -> None:
        pass
