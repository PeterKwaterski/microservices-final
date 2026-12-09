from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


ProviderName = Literal['google', 'microsoft']
ConnectionStatus = Literal['active', 'revoked', 'error']
BackfillStatus = Literal['started', 'completed', 'error']


class RegisterConnectionRequest(BaseModel):
    provider: ProviderName
    mailbox_email: EmailStr
    refresh_token: str
    access_token: str | None = None
    access_token_expires_at: datetime | None = None
    provider_account_id: str | None = None


class ConnectionSummary(BaseModel):
    mailbox_email: EmailStr
    provider: ProviderName
    status: ConnectionStatus
    provider_account_id: str | None = None
    backfill_completed_at: datetime | None = None
    backfill_error: str | None = None
    backfill_max_messages: int | None = None
    backfill_imported_count: int = 0
    backfill_target_count: int | None = None


class RegisterConnectionResponse(ConnectionSummary):
    backfill_status: BackfillStatus = 'started'


class ConnectionListResponse(BaseModel):
    items: list[ConnectionSummary] = Field(default_factory=list)


class RevokeConnectionResponse(BaseModel):
    mailbox_email: EmailStr
    status: ConnectionStatus = 'revoked'
