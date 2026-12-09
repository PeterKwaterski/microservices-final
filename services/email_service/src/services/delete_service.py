from datetime import datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from middleware.internal_auth import CallerContext
from providers.registry import get_mail_provider
from repositories.connections_repo import get_connection, update_connection_tokens
import logging

from repositories.emails_repo import get_email, get_emails
from schemas.emails import DeleteMessageResponse, EmptyFolderResponse
from services.ingest_pipeline import apply_deleted_message

logger = logging.getLogger(__name__)
MAX_EMPTY_FOLDER_MESSAGES = 1000


async def delete_message(
    caller: CallerContext,
    session: AsyncSession,
    email_id: UUID,
) -> DeleteMessageResponse:
    """Move a message to the provider's Trash / Deleted Items, then remove it here.

    The provider is updated first so a failure there leaves both sides unchanged. The local
    soft delete publishes mail.message.deleted through the outbox; the provider's own change
    notification for the trash is then recognised as a deletion and ignored.
    """
    row = await get_email(session, caller.user_id, email_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Email not found')
    summary = row.summary
    provider_message_id = summary.provider_message_id
    mailbox_email = summary.connection_mailbox_email
    if not provider_message_id or not mailbox_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Email is missing provider identifiers',
        )

    conn_row = await get_connection(session, caller.user_id, mailbox_email)
    if conn_row is None or conn_row.connection.status != 'active':
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Mailbox is not connected')
    connection = conn_row.connection
    tokens = conn_row.tokens

    async def on_token_update(
        *,
        access_token: str,
        access_token_expires_at: datetime | None,
        refresh_token: str | None = None,
    ) -> None:
        await update_connection_tokens(
            session,
            connection,
            access_token=access_token,
            access_token_expires_at=access_token_expires_at,
            refresh_token=refresh_token,
        )

    await get_mail_provider(connection.provider).trash_message(
        refresh_token=tokens.refresh_token,
        access_token=tokens.access_token,
        access_token_expires_at=tokens.access_token_expires_at,
        on_token_update=on_token_update,
        provider_message_id=provider_message_id,
    )
    await apply_deleted_message(
        session,
        user_id=caller.user_id,
        mailbox_email=mailbox_email,
        provider=connection.provider,
        provider_message_id=provider_message_id,
        source='user',
    )
    await session.commit()
    return DeleteMessageResponse(email_id=email_id, status='deleted')


async def empty_junk(
    caller: CallerContext,
    session: AsyncSession,
    *,
    mailbox_email: str | None = None,
) -> EmptyFolderResponse:
    """Move every message in Junk to the provider's Trash (like Outlook's "Empty folder")."""
    email_ids: list[UUID] = []
    page = 1
    while len(email_ids) < MAX_EMPTY_FOLDER_MESSAGES:
        rows, _ = await get_emails(
            session, caller.user_id, page, 100, mailbox_email=mailbox_email, folder_semantic='junk'
        )
        if not rows:
            break
        email_ids.extend(row.summary.email_id for row in rows)
        page += 1
    deleted = failed = 0
    for email_id in email_ids[:MAX_EMPTY_FOLDER_MESSAGES]:
        try:
            await delete_message(caller, session, email_id)
            deleted += 1
        except Exception:
            await session.rollback()
            failed += 1
            logger.exception('empty junk: delete failed user=%s email_id=%s', caller.user_id, email_id)
    return EmptyFolderResponse(deleted=deleted, failed=failed)
