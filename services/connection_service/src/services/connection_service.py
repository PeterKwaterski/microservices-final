from typing import cast

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import ProviderConnection
from kafka.producer import publish_connection_changed
from repositories import connections_repo
from schemas.connections import (
    Capability,
    ConnectionListResponse,
    ConnectionSummary,
    ProviderName,
    RegisterConnectionRequest,
    RegisterConnectionResponse,
    RevokeConnectionResponse,
    TokenBundleResponse,
)


def _account_key(body: RegisterConnectionRequest) -> str:
    if body.account_key:
        return body.account_key.strip()
    if body.mailbox_email:
        return str(body.mailbox_email).strip().lower()
    raise HTTPException(status_code=400, detail='account_key or mailbox_email required')


def _to_summary(row: ProviderConnection, capabilities: list[str]) -> ConnectionSummary:
    mailbox = row.account_key if '@' in row.account_key else None
    return ConnectionSummary(
        id=row.id,
        account_key=row.account_key,
        mailbox_email=mailbox,  # type: ignore[arg-type]
        provider=cast(ProviderName, row.provider),
        status=cast(str, row.status),  # type: ignore[arg-type]
        capabilities=cast(list[Capability], capabilities),
        provider_account_id=row.provider_account_id,
    )


async def register_connection(
    caller,
    session: AsyncSession,
    body: RegisterConnectionRequest,
) -> RegisterConnectionResponse:
    account_key = _account_key(body)
    row = await connections_repo.upsert_connection(
        session,
        user_id=caller.user_id,
        provider=body.provider,
        account_key=account_key,
        refresh_token=body.refresh_token,
        access_token=body.access_token,
        access_token_expires_at=body.access_token_expires_at,
        provider_account_id=body.provider_account_id,
    )
    capabilities = await connections_repo.get_capabilities(session, row.id)
    await session.flush()
    await publish_connection_changed(
        user_id=caller.user_id,
        account_key=account_key,
        provider=body.provider,
        capabilities=capabilities,
        event='linked',
        backfill_max_messages=body.backfill_max_messages,
    )
    summary = _to_summary(row, capabilities)
    return RegisterConnectionResponse(**summary.model_dump(), backfill_status='started')


async def list_user_connections(caller, session: AsyncSession) -> ConnectionListResponse:
    rows = await connections_repo.list_connections(session, caller.user_id)
    items: list[ConnectionSummary] = []
    for row in rows:
        if row.status == 'revoked':
            continue
        caps = await connections_repo.get_capabilities(session, row.id)
        items.append(_to_summary(row, caps))
    return ConnectionListResponse(items=items)


async def disconnect(
    caller, session: AsyncSession, account_key: str
) -> RevokeConnectionResponse:
    normalized = account_key.strip().lower()
    row = await connections_repo.revoke_connection(session, caller.user_id, normalized)
    if row is None:
        raise HTTPException(status_code=404, detail='Connection not found')
    capabilities = await connections_repo.get_capabilities(session, row.id)
    await session.flush()
    await publish_connection_changed(
        user_id=caller.user_id,
        account_key=row.account_key,
        provider=row.provider,
        capabilities=capabilities,
        event='unlinked',
    )
    return RevokeConnectionResponse(account_key=row.account_key)


async def token_bundle_for_account(
    session: AsyncSession,
    user_id: str,
    account_key: str,
) -> TokenBundleResponse:
    row = await connections_repo.get_connection_by_account(session, user_id, account_key)
    if row is None or row.status != 'active':
        raise HTTPException(status_code=404, detail='Connection not found')
    tokens = connections_repo.decrypt_tokens(row)
    caps = await connections_repo.get_capabilities(session, row.id)
    return TokenBundleResponse(
        provider=cast(ProviderName, row.provider),
        account_key=row.account_key,
        refresh_token=tokens.refresh_token,
        access_token=tokens.access_token,
        access_token_expires_at=tokens.access_token_expires_at,
        capabilities=cast(list[Capability], caps),
    )
