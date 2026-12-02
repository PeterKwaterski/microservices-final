from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Literal

class EmailSummary(BaseModel):
    id: str
    thread_id: str
    subject: str
    from_address: str
    to: str
    snippet: str
    recived_at: datetime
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
    thread_id: str
    messages: list[EmailDetail]

class CreateDraftRequest(BaseModel):
    to: str
    cc: Optional[str]
    bcc: Optional[str]
    subject: str
    body_text: str
    body_html: Optional[str]
    reply_id: str

class DraftResponse(BaseModel):
    draft_id: str
    status: Literal['created', 'updated']

class SendDraftResponse(BaseModel):
    message_id: str
    status: Literal['queued', 'sent']

class UserContext(BaseModel):
    user_id: str
    email: str
    access_token: str
    scopes: Optional[str]

class TokenPayload(BaseModel):
    sub: int
    exp: int
    claims: Optional[str]