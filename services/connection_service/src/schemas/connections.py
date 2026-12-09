from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

ProviderName = Literal['google', 'microsoft', 'github']
ConnectionStatus = Literal['active', 'revoked', 'error']
Capability = Literal['mail', 'teams_chat', 'github_api']
BackfillStatus = Literal['started', 'completed', 'error']


class RegisterConnectionRequest(BaseModel):
    provider: ProviderName
    mailbox_email: EmailStr | None = None
    account_key: str | None = None
    refresh_token: str
    access_token: str | None = None
    access_token_expires_at: datetime | None = None
    provider_account_id: str | None = None
    backfill_max_messages: int | None = Field(default=None, ge=1, le=500)


class ConnectionSummary(BaseModel):
    id: UUID
    account_key: str
    mailbox_email: EmailStr | None = None
    provider: ProviderName
    status: ConnectionStatus
    capabilities: list[Capability] = Field(default_factory=list)
    provider_account_id: str | None = None


class RegisterConnectionResponse(ConnectionSummary):
    backfill_status: BackfillStatus = 'started'


class ConnectionListResponse(BaseModel):
    items: list[ConnectionSummary] = Field(default_factory=list)


class RevokeConnectionResponse(BaseModel):
    account_key: str
    status: ConnectionStatus = 'revoked'


class TokenBundleResponse(BaseModel):
    provider: ProviderName
    account_key: str
    refresh_token: str
    access_token: str | None
    access_token_expires_at: datetime | None
    capabilities: list[Capability]


class GithubRepoGrantItem(BaseModel):
    owner: str
    repo: str
    repo_id: int | None = None


class SetGithubReposRequest(BaseModel):
    repos: list[GithubRepoGrantItem]


class GithubRepoGrantResponse(BaseModel):
    items: list[GithubRepoGrantItem]
