from typing import Literal, cast
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from clients.orchestrator_client import generate_draft as orchestrator_generate_draft
from exceptions import UpstreamLlmError
from middleware.internal_auth import CallerContext
from repositories.drafts_repo import (
    get_draft,
    insert_draft,
    mark_draft_send_queued,
    update_draft_fields,
)
from schemas.emails import (
    DraftResponse,
    DraftSendOverrides,
    DraftSendStatusResponse,
    GeneratedDraftContent,
    GenerateDraftRequest,
    SendDraftResponse,
)
from services.draft_outbox import enqueue_draft_send


def llm_status_to_http(status_code: int) -> int:
    if status_code in {404, 502, 503, 504}:
        return status_code
    if 400 <= status_code < 500:
        return status_code
    return status.HTTP_502_BAD_GATEWAY


async def store_draft(
    caller: CallerContext,
    session: AsyncSession,
    thread_id: UUID,
    content: GeneratedDraftContent,
) -> DraftResponse:
    draft_id = await insert_draft(session, caller.user_id, thread_id, content)
    await session.commit()
    return DraftResponse(draft_id=draft_id, status='created')


async def create_draft(
    caller: CallerContext,
    session: AsyncSession,
    body: GenerateDraftRequest,
) -> DraftResponse:
    try:
        content = await orchestrator_generate_draft(caller, body.thread_id)
    except UpstreamLlmError as e:
        raise HTTPException(
            status_code=llm_status_to_http(e.status_code),
            detail=e.message,
        ) from e
    draft_id = await insert_draft(session, caller.user_id, body.thread_id, content)
    await session.commit()
    return DraftResponse(draft_id=draft_id, status='created')


async def send_draft(
    caller: CallerContext,
    session: AsyncSession,
    draft_id: UUID,
    overrides: DraftSendOverrides | None = None,
) -> SendDraftResponse:
    draft = await get_draft(session, caller.user_id, draft_id)
    if draft is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Draft not found')
    if draft.send_status == 'queued':
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Draft send already queued')
    if draft.send_status == 'sent':
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Draft already sent')

    if overrides is not None and overrides.model_dump(exclude_none=True):
        draft = await update_draft_fields(session, caller.user_id, draft_id, overrides)
        assert draft is not None

    overrides_payload = overrides.model_dump(exclude_none=True) if overrides else None
    await mark_draft_send_queued(session, draft)
    await enqueue_draft_send(
        session,
        user_id=caller.user_id,
        draft_id=draft_id,
        overrides=overrides_payload,
    )
    await session.commit()
    return SendDraftResponse(draft_id=draft_id, status='queued')


async def get_draft_send_status(
    caller: CallerContext,
    session: AsyncSession,
    draft_id: UUID,
) -> DraftSendStatusResponse:
    draft = await get_draft(session, caller.user_id, draft_id)
    if draft is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Draft not found')
    send_status = cast(
        Literal['idle', 'queued', 'sent', 'failed'],
        draft.send_status,
    )
    return DraftSendStatusResponse(
        draft_id=draft.draft_id,
        send_status=send_status,
        send_error=draft.send_error,
        sent_provider_message_id=draft.sent_provider_message_id,
    )