from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Draft
from schemas.emails import DraftSendOverrides, GeneratedDraftContent


async def insert_draft(
    session: AsyncSession,
    user_id: str,
    thread_id: UUID,
    content: GeneratedDraftContent,
) -> UUID:
    draft = Draft(
        user_id=user_id,
        thread_id=thread_id,
        reply_id=content.reply_id,
        to_address=content.to,
        cc=content.cc,
        bcc=content.bcc,
        subject=content.subject,
        body_text=content.body_text,
        body_html=content.body_html,
    )
    session.add(draft)
    await session.flush()
    return draft.draft_id


async def get_draft(
    session: AsyncSession,
    user_id: str,
    draft_id: UUID,
) -> Draft | None:
    stmt = select(Draft).where(Draft.user_id == user_id, Draft.draft_id == draft_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


_REUSABLE_SEND_STATUSES = ('idle', 'failed', 'queued')


async def get_latest_draft_for_thread(
    session: AsyncSession,
    user_id: str,
    thread_id: UUID,
) -> Draft | None:
    active_first = case(
        (Draft.send_status.in_(_REUSABLE_SEND_STATUSES), 0),
        else_=1,
    )
    stmt = (
        select(Draft)
        .where(Draft.user_id == user_id, Draft.thread_id == thread_id)
        .order_by(active_first, Draft.created_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


def merge_overrides(
    draft: Draft,
    overrides: DraftSendOverrides | None,
) -> dict[str, object]:
    if overrides is None:
        return {}
    patch: dict[str, object] = {}
    if overrides.to is not None:
        patch['to_address'] = overrides.to
    if overrides.cc is not None:
        patch['cc'] = overrides.cc
    if overrides.bcc is not None:
        patch['bcc'] = overrides.bcc
    if overrides.subject is not None:
        patch['subject'] = overrides.subject
    if overrides.body_text is not None:
        patch['body_text'] = overrides.body_text
    if overrides.body_html is not None:
        patch['body_html'] = overrides.body_html
    for key, value in patch.items():
        setattr(draft, key, value)
    return patch


async def update_draft_fields(
    session: AsyncSession,
    user_id: str,
    draft_id: UUID,
    overrides: DraftSendOverrides | None,
) -> Draft | None:
    draft = await get_draft(session, user_id, draft_id)
    if draft is None:
        return None
    patch = merge_overrides(draft, overrides)
    if patch:
        await session.flush()
    return draft


async def mark_draft_send_queued(session: AsyncSession, draft: Draft) -> None:
    draft.send_status = 'queued'
    draft.send_error = None
    draft.send_requested_at = datetime.now(UTC)
    await session.flush()


async def mark_draft_send_sent(
    session: AsyncSession,
    draft: Draft,
    *,
    provider_message_id: str,
) -> None:
    draft.send_status = 'sent'
    draft.send_error = None
    draft.sent_provider_message_id = provider_message_id
    await session.flush()


async def mark_draft_send_failed(
    session: AsyncSession,
    draft: Draft,
    *,
    error: str,
) -> None:
    draft.send_status = 'failed'
    draft.send_error = error
    await session.flush()
