from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Draft
from middleware.internal_auth import CallerContext
from providers.registry import get_mail_provider
from providers.types import SendMessageRequest
from repositories.connections_repo import to_connection_row, update_connection_tokens
from schemas.emails import DraftSendOverrides, SendDraftResponse
from services.connection_service import resolve_connection_for_send
from services.ingest_pipeline import apply_ingested_message


def overrides_from_dict(data: dict | None) -> DraftSendOverrides | None:
    if not data:
        return None
    return DraftSendOverrides.model_validate(data)


async def send_draft_via_provider(
    caller: CallerContext,
    session: AsyncSession,
    draft: Draft,
    overrides: DraftSendOverrides | None = None,
) -> str:
    connection = await resolve_connection_for_send(session, caller.user_id, draft, overrides)
    connection_row = to_connection_row(connection)
    tokens = connection_row.tokens
    provider = get_mail_provider(connection.provider)

    to_address = draft.to_address or ''
    subject = draft.subject or ''
    body_text = draft.body_text or ''
    body_html = draft.body_html
    cc = draft.cc
    bcc = draft.bcc
    if overrides is not None:
        if overrides.to is not None:
            to_address = overrides.to
        if overrides.subject is not None:
            subject = overrides.subject
        if overrides.body_text is not None:
            body_text = overrides.body_text
        if overrides.body_html is not None:
            body_html = overrides.body_html
        if overrides.cc is not None:
            cc = overrides.cc
        if overrides.bcc is not None:
            bcc = overrides.bcc

    reply_provider_id: str | None = None
    if draft.reply_id is not None:
        from sqlalchemy import select

        from db.models import EmailSummary

        stmt = select(EmailSummary.provider_message_id).where(
            EmailSummary.user_id == caller.user_id,
            EmailSummary.email_id == draft.reply_id,
        )
        result = await session.execute(stmt)
        reply_provider_id = result.scalar_one_or_none()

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

    send_result = await provider.send_message(
        mailbox_email=connection.mailbox_email,
        refresh_token=tokens.refresh_token,
        access_token=tokens.access_token,
        access_token_expires_at=tokens.access_token_expires_at,
        on_token_update=on_token_update,
        message=SendMessageRequest(
            to=to_address,
            cc=cc,
            bcc=bcc,
            subject=subject,
            body_text=body_text,
            body_html=body_html,
            reply_provider_message_id=reply_provider_id,
        ),
    )
    provider_message_id = send_result.provider_message_id
    ingested = await provider.fetch_message_as_ingested(
        mailbox_email=connection.mailbox_email,
        refresh_token=tokens.refresh_token,
        access_token=tokens.access_token,
        access_token_expires_at=tokens.access_token_expires_at,
        on_token_update=on_token_update,
        message_id=provider_message_id,
        folder='SENT',
    )
    await apply_ingested_message(
        session,
        user_id=caller.user_id,
        mailbox_email=connection.mailbox_email,
        provider=connection.provider,
        message=ingested,
        source='sync',
    )
    return provider_message_id


async def send_draft_for_user(
    session: AsyncSession,
    user_id: str,
    draft: Draft,
    overrides: DraftSendOverrides | None = None,
) -> str:
    caller = CallerContext(user_id=user_id, email=None, authorization=None)
    return await send_draft_via_provider(caller, session, draft, overrides)


async def queue_draft_send(
    caller: CallerContext,
    session: AsyncSession,
    draft: Draft,
    overrides: DraftSendOverrides | None = None,
) -> SendDraftResponse:
    provider_message_id = await send_draft_via_provider(caller, session, draft, overrides)
    await session.commit()
    try:
        message_uuid = UUID(provider_message_id)
    except ValueError:
        message_uuid = uuid4()
    return SendDraftResponse(draft_id=draft.draft_id, message_id=message_uuid, status='sent')