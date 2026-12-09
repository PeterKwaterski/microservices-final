from dataclasses import dataclass, field
from datetime import datetime


# Canonical folder for messages in the provider's Trash / Deleted Items. Sync treats
# messages in this folder as deleted so a trashed message never reappears in the inbox.
TRASH_FOLDER = 'Trash'


@dataclass(frozen=True)
class ProviderCapabilities:
    supports_full_text_search: bool = True
    supports_native_threads: bool = True
    supports_server_drafts: bool = True


@dataclass(frozen=True)
class IngestedMessage:
    provider_message_id: str
    provider_thread_key: str | None
    folder: str | None
    subject: str | None
    from_address: str | None
    to_address: str | None
    cc: str | None
    bcc: str | None
    snippet: str | None
    body_text: str | None
    body_html: str | None
    received_at: datetime
    read: bool


@dataclass(frozen=True)
class SendMessageRequest:
    to: str
    cc: str | None
    bcc: str | None
    subject: str
    body_text: str
    body_html: str | None
    reply_provider_message_id: str | None = None


@dataclass(frozen=True)
class SendMessageResult:
    provider_message_id: str


@dataclass(frozen=True)
class MoveMessageResult:
    folder: str

@dataclass(frozen=True)
class LiveSyncRegistration:
    gmail_history_id: str | None = None
    watch_expiration: datetime | None = None
    graph_subscription_id: str | None = None
    graph_client_state: str | None = None
    subscription_expires_at: datetime | None = None

@dataclass(frozen=True)
class WebhookProcessResult:
    message_ids: list[str] = field(default_factory=list)
    deleted_message_ids: list[str] = field(default_factory=list)
    gmail_history_id: str | None = None


@dataclass(frozen=True)
class MailboxCatchUpResult:
    message_ids: list[str] = field(default_factory=list)
    deleted_message_ids: list[str] = field(default_factory=list)
    gmail_history_id: str | None = None
    graph_delta_link: str | None = None
