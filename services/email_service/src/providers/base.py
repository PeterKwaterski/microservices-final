from collections.abc import AsyncIterator
from datetime import datetime
from typing import Protocol

from providers.types import (
    IngestedMessage,
    ProviderCapabilities,
    SendMessageRequest,
    SendMessageResult,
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

    def capabilities(self) -> ProviderCapabilities:
        pass