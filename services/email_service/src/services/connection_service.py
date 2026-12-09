from typing import cast

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Draft, EmailConnection
from middleware.internal_auth import CallerContext
from repositories.connections_repo import get_connection, list_connections, revoke_connection, upsert_connection
from repositories.emails_repo import get_email
from schemas.connections import (
    ConnectionListResponse,
    ConnectionSummary,
    ProviderName,
    RegisterConnectionRequest,
    RegisterConnectionResponse,
    RevokeConnectionResponse,
)
from schemas.emails import DraftSendOverrides
from services.connection_outbox import enqueue_connection_changed


def to_connection_summary(row: EmailConnection) -> ConnectionSummary:
    return ConnectionSummary(
        mailbox_email=row.mailbox_email,
        provider=cast(ProviderName, row.provider),
        status=row.status,
        provider_account_id=row.provider_account_id,
        backfill_completed_at=row.backfill_completed_at,
        backfill_error=row.backfill_error,
        backfill_max_messages=row.backfill_max_messages,
        backfill_imported_count=row.backfill_imported_count or 0,
        backfill_target_count=row.backfill_target_count,
    )


async def register_connection(
    caller: CallerContext,
    session: AsyncSession,
    body: RegisterConnectionRequest,
) -> RegisterConnectionResponse:
    row = await upsert_connection(
        session,
        caller.user_id,
        body.provider,
        str(body.mailbox_email),
        body.refresh_token,
        access_token=body.access_token,
        access_token_expires_at=body.access_token_expires_at,
        provider_account_id=body.provider_account_id,
    )
    await enqueue_connection_changed(
        session,
        user_id=caller.user_id,
        mailbox_email=str(body.mailbox_email),
        provider=body.provider,
    )
    await session.commit()
    summary = to_connection_summary(row)
    return RegisterConnectionResponse(**summary.model_dump(), backfill_status='started')


async def disconnect_mailbox(
    caller: CallerContext,
    session: AsyncSession,
    mailbox_email: str,
) -> RevokeConnectionResponse:
    normalized = normalize_email(mailbox_email)
    if not normalized:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Invalid mailbox email')

    row = await get_connection(session, caller.user_id, normalized)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Connection not found')

    connection = row.connection
    if connection.status == 'revoked':
        return RevokeConnectionResponse(mailbox_email=connection.mailbox_email, status='revoked')

    await revoke_connection(session, caller.user_id, normalized)
    await enqueue_connection_changed(
        session,
        user_id=caller.user_id,
        mailbox_email=normalized,
        provider=connection.provider,
        event='unlinked',
    )
    await session.commit()
    return RevokeConnectionResponse(mailbox_email=normalized, status='revoked')


async def list_user_connections(
    caller: CallerContext,
    session: AsyncSession,
) -> ConnectionListResponse:
    rows = await list_connections(session, caller.user_id)
    return ConnectionListResponse(items=[to_connection_summary(row) for row in rows])


def normalize_email(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    return cleaned or None


async def resolve_connection_for_send(
    session: AsyncSession,
    user_id: str,
    draft: Draft,
    overrides: DraftSendOverrides | None,
) -> EmailConnection:
    connections = await list_connections(session, user_id)
    active = [row for row in connections if row.status == 'active']
    if not active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='No active mailbox connection',
        )

    override_mailbox = None
    if overrides is not None:
        override_mailbox = normalize_email(overrides.mailbox_email)

    if override_mailbox:
        for row in active:
            if normalize_email(row.mailbox_email) == override_mailbox:
                return row
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Mailbox connection not found for override',
        )

    if draft.reply_id is not None:
        reply = await get_email(session, user_id, draft.reply_id)
        if reply is not None:
            mailbox = normalize_email(reply.summary.connection_mailbox_email)
            if mailbox:
                for row in active:
                    if normalize_email(row.mailbox_email) == mailbox:
                        return row
            delivery = normalize_email(reply.summary.to_address)
            if delivery:
                for row in active:
                    if normalize_email(row.mailbox_email) == delivery:
                        return row

    draft_to = normalize_email(draft.to_address)
    if draft_to:
        matches = [row for row in active if normalize_email(row.mailbox_email) == draft_to]
        if len(matches) == 1:
            return matches[0]

    if len(active) == 1:
        return active[0]

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail='Could not resolve mailbox connection for send; specify mailbox_email',
    )
