from datetime import UTC, datetime
from typing import Literal, cast
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from config import AGENT_FOLDER_JUNK, AGENT_FOLDER_REVIEW
from middleware.internal_auth import CallerContext
from providers.registry import get_mail_provider
from repositories.connections_repo import get_connection, update_connection_tokens
from repositories.emails_repo import get_email, update_email_folder
from repositories.outbox_repo import (
    AGGREGATE_MAIL_MESSAGE,
    EVENT_MAIL_MESSAGE_UPDATED,
    enqueue_outbox_event,
)
from schemas.emails import AgentMoveCategory, MoveMessageResponse
from services.outbox_payloads import message_updated_payload

IngestSourceAgent: Literal['sync'] = 'sync'


def folder_name_for_category(category: AgentMoveCategory) -> str | None:
    if category == 'junk':
        return AGENT_FOLDER_JUNK
    if category == 'draft_ready':
        return AGENT_FOLDER_REVIEW
    return None


async def move_message_by_category(
    caller: CallerContext,
    session: AsyncSession,
    email_id: UUID,
    category: AgentMoveCategory,
) -> MoveMessageResponse:
    row = await get_email(session, caller.user_id, email_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Email not found')

    summary = row.summary
    if category == 'needs_attention':
        # Stays in the inbox; record the decision so the UI can show it.
        summary.agent_category = category
        await session.flush()
        return MoveMessageResponse(
            email_id=email_id,
            category=category,
            action='none',
            folder=None,
        )

    provider_message_id = summary.provider_message_id
    mailbox_email = summary.connection_mailbox_email
    if not provider_message_id or not mailbox_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Email is missing provider identifiers',
        )

    target_folder = folder_name_for_category(category)
    assert target_folder is not None

    conn_row = await get_connection(session, caller.user_id, mailbox_email)
    if conn_row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Mailbox connection not found')

    connection = conn_row.connection
    if connection.status != 'active':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Mailbox connection is not active',
        )

    tokens = conn_row.tokens
    provider = get_mail_provider(connection.provider)
    remove_from_inbox = category == 'junk'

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

    move_result = await provider.move_message(
        mailbox_email=mailbox_email,
        refresh_token=tokens.refresh_token,
        access_token=tokens.access_token,
        access_token_expires_at=tokens.access_token_expires_at,
        on_token_update=on_token_update,
        provider_message_id=provider_message_id,
        target_folder_name=target_folder,
        remove_from_inbox=remove_from_inbox,
    )

    folder_update = await update_email_folder(
        session,
        caller.user_id,
        email_id,
        move_result.folder,
    )
    if folder_update is not None and folder_update.updated:
        occurred_at = datetime.now(UTC)
        await enqueue_outbox_event(
            session,
            aggregate_type=AGGREGATE_MAIL_MESSAGE,
            event_type=EVENT_MAIL_MESSAGE_UPDATED,
            payload=message_updated_payload(
                user_id=caller.user_id,
                mailbox_email=mailbox_email,
                provider=cast(str, connection.provider),
                email_id=email_id,
                provider_message_id=provider_message_id,
                occurred_at=occurred_at,
                source=IngestSourceAgent,
            ),
        )

    summary.agent_category = category
    await session.commit()
    return MoveMessageResponse(
        email_id=email_id,
        category=category,
        action='moved',
        folder=move_result.folder,
    )
