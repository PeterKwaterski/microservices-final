from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ProviderName = Literal['google', 'microsoft', 'github']
Capability = Literal['mail', 'teams_chat', 'github_api']
ConnectionStatus = Literal['active', 'revoked', 'error']
BackfillStatus = Literal['started', 'completed', 'error']


class ConnectionSummary(BaseModel):
    mailbox_email: str  # an email for mail providers, the login for GitHub
    provider: ProviderName
    status: ConnectionStatus
    capabilities: list[Capability] = Field(default_factory=list)
    provider_account_id: str | None = None
    backfill_completed_at: datetime | None = None
    backfill_error: str | None = None
    backfill_max_messages: int | None = None
    backfill_imported_count: int = 0
    backfill_target_count: int | None = None


class RegisterConnectionPayload(BaseModel):
    provider: ProviderName
    mailbox_email: str  # an email for mail providers, the login for GitHub
    account_key: str | None = None
    refresh_token: str
    access_token: str | None = None
    access_token_expires_at: datetime | None = None
    provider_account_id: str | None = None
    backfill_max_messages: int | None = Field(default=None, ge=1, le=500)


class RegisterConnectionResponse(ConnectionSummary):
    backfill_status: BackfillStatus = 'started'


class RevokeConnectionResponse(BaseModel):
    mailbox_email: str  # an email for mail providers, the login for GitHub
    status: ConnectionStatus = 'revoked'


class ConnectionListResponse(BaseModel):
    items: list[ConnectionSummary] = Field(default_factory=list)


class ProviderAuthorizeResponse(BaseModel):
    authorize_url: str
