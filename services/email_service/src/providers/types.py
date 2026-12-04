from dataclasses import dataclass
from datetime import datetime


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