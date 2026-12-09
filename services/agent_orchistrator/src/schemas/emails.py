from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from schemas.context import ProposedFact


AgentMoveCategory = Literal['junk', 'needs_attention', 'draft_ready']
MailCategory = Literal['junk', 'needs_attention', 'draft_ready']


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


class DraftResponse(BaseModel):
    draft_id: UUID
    status: Literal['created', 'updated']


class MoveMessageRequest(BaseModel):
    category: AgentMoveCategory


class MoveMessageResponse(BaseModel):
    email_id: UUID
    category: AgentMoveCategory
    action: Literal['moved', 'none']
    folder: str | None = None


class ClassifyAndExtractResult(BaseModel):
    category: MailCategory
    proposed_facts: list[ProposedFact] = Field(default_factory=list)


class IngestedEventPayload(BaseModel):
    event_version: int = 1
    user_id: str
    mailbox_email: str
    provider: str
    email_id: str
    provider_message_id: str | None = None
    occurred_at: str
    source: Literal['backfill', 'sync', 'webhook']
    read: bool | None = None


class AgentFailureUpsertRequest(BaseModel):
    email_id: UUID
    mailbox_email: str | None = None
    action: Literal['classify', 'move', 'draft', 'pipeline']
    payload: dict = Field(default_factory=dict)
    error: str


class AgentFailureResponse(BaseModel):
    id: UUID
    user_id: str
    email_id: UUID
    mailbox_email: str | None = None
    action: Literal['classify', 'move', 'draft', 'pipeline']
    payload: dict = Field(default_factory=dict)
    error: str
    retry_count: int = 0
    next_retry_at: datetime | None = None
    resolved_at: datetime | None = None
    created_at: datetime | None = None


class AgentFailurePendingListResponse(BaseModel):
    items: list[AgentFailureResponse]
