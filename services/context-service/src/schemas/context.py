from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

FactSource = Literal['email_ingest', 'draft_generation', 'user_memory', 'workflow']
MergeAction = Literal['insert', 'supersede', 'ignore']


class ProposedFact(BaseModel):
    fact_type: str
    summary: str
    entity: str | None = None
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    evidence: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class FactsProposedEvent(BaseModel):
    event_version: int = 1
    user_id: str
    source: FactSource
    source_id: str
    mailbox_email: str | None = None
    occurred_at: str
    facts: list[ProposedFact] = Field(default_factory=list)


class ContextQueryRequest(BaseModel):
    user_id: str
    query_text: str
    limit: int = Field(default=8, ge=1, le=50)
    fact_types: list[str] | None = None


class ContextQueryItem(BaseModel):
    id: UUID
    fact_type: str
    summary: str
    entity: str | None = None
    score: float


class ContextQueryResponse(BaseModel):
    items: list[ContextQueryItem] = Field(default_factory=list)
    prompt_block: str = ''


class FactsListItem(BaseModel):
    id: UUID
    fact_type: str
    summary: str
    entity: str | None = None
    source: str
    created_at: datetime


class FactsListResponse(BaseModel):
    items: list[FactsListItem]
    total: int
    page: int
    page_size: int


class FactDeactivateRequest(BaseModel):
    user_id: str


class MergeDecision(BaseModel):
    action: MergeAction
    fact_type: str
    summary: str
    entity: str | None = None
    supersede_fact_id: UUID | None = None
