from uuid import UUID

from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Literal

class EmailSummary(BaseModel):
    email_id: UUID
    thread_id: UUID
    subject: str
    from_address: str
    to: str
    snippet: str
    received_at: datetime
    read: bool
    connection_mailbox_email: Optional[str] = None
    agent_category: Optional[str] = None  # junk | needs_attention | draft_ready; None = not classified

class EmailDetail(BaseModel):
    summary: EmailSummary
    cc: str
    bcc: str
    body_text: str
    body_html: str
    attachments: list

class EmailListResponse(BaseModel):
    items: list[EmailSummary]
    total: int
    page: int
    page_size: int

class ThreadResponse(BaseModel):
    thread_id: UUID
    messages: list[EmailDetail]
    mailbox_email: Optional[str] = None

AgentMoveCategory = Literal['junk', 'needs_attention', 'draft_ready']


class MoveMessageRequest(BaseModel):
    category: AgentMoveCategory


class DeleteMessageResponse(BaseModel):
    email_id: UUID
    status: Literal['deleted']


class EmptyFolderResponse(BaseModel):
    deleted: int
    failed: int


class MoveMessageResponse(BaseModel):
    email_id: UUID
    category: AgentMoveCategory
    action: Literal['moved', 'none']
    folder: str | None = None


class GenerateDraftRequest(BaseModel):
    thread_id: UUID


class GeneratedDraftContent(BaseModel):
    to: str
    cc: Optional[str] = None
    bcc: Optional[str] = None
    subject: str
    body_text: str
    body_html: Optional[str] = None
    reply_id: UUID


class StoreDraftRequest(BaseModel):
    thread_id: UUID
    content: GeneratedDraftContent


class DraftSendOverrides(BaseModel):
    to: Optional[str] = None
    cc: Optional[str] = None
    bcc: Optional[str] = None
    subject: Optional[str] = None
    body_text: Optional[str] = None
    body_html: Optional[str] = None
    mailbox_email: Optional[str] = None

class DraftResponse(BaseModel):
    draft_id: UUID
    status: Literal['created', 'updated']

class SendDraftResponse(BaseModel):
    draft_id: UUID
    message_id: UUID | None = None
    status: Literal['queued', 'sent']


class DraftSendStatusResponse(BaseModel):
    draft_id: UUID
    send_status: Literal['idle', 'queued', 'sent', 'failed']
    send_error: Optional[str] = None
    sent_provider_message_id: Optional[str] = None


class DraftDetailResponse(BaseModel):
    draft_id: UUID
    thread_id: UUID
    send_status: Literal['idle', 'queued', 'sent', 'failed']
    content: GeneratedDraftContent
