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

class CreateDraftRequest(BaseModel):
    to: str
    cc: Optional[str]
    bcc: Optional[str]
    subject: str
    body_text: str
    body_html: Optional[str]
    reply_id: UUID

class DraftResponse(BaseModel):
    draft_id: UUID
    status: Literal['created', 'updated']

class SendDraftResponse(BaseModel):
    message_id: UUID
    status: Literal['queued', 'sent']

class UserContext(BaseModel):
    user_id: str
    email: str
    access_token: str
    scopes: Optional[str]