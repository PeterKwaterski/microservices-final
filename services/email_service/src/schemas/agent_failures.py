from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

AgentFailureAction = Literal['classify', 'move', 'draft', 'pipeline']


class AgentFailureUpsertRequest(BaseModel):
    email_id: UUID
    mailbox_email: str | None = None
    action: AgentFailureAction
    payload: dict[str, Any] = Field(default_factory=dict)
    error: str


class AgentFailureResponse(BaseModel):
    id: UUID
    user_id: str
    email_id: UUID
    mailbox_email: str | None
    action: AgentFailureAction
    payload: dict[str, Any]
    error: str
    retry_count: int
    next_retry_at: datetime
    resolved_at: datetime | None
    created_at: datetime


class AgentFailurePendingListResponse(BaseModel):
    items: list[AgentFailureResponse]


class AgentFailureResolveResponse(BaseModel):
    id: UUID
    resolved: bool
