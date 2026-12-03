from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from clients.llm_client import generate_draft as llm_generate_draft
from exceptions import UpstreamLlmError
from middleware.internal_auth import CallerContext
from repositories.drafts_repo import get_draft, insert_draft, update_draft_fields
from schemas.emails import (
    DraftResponse,
    DraftSendOverrides,
    GenerateDraftRequest,
    SendDraftResponse,
)
from services.send_queue import queue_draft_send


def llm_status_to_http(status_code: int) -> int:
    if status_code in {404, 502, 503, 504}:
        return status_code
    if 400 <= status_code < 500:
        return status_code
    return status.HTTP_502_BAD_GATEWAY


async def create_draft(
    caller: CallerContext,
    session: AsyncSession,
    body: GenerateDraftRequest,
) -> DraftResponse:
    try:
        content = await llm_generate_draft(caller, body.thread_id)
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
    if overrides is not None and overrides.model_dump(exclude_none=True):
        draft = await update_draft_fields(session, caller.user_id, draft_id, overrides)
        assert draft is not None
        await session.commit()
    response = await queue_draft_send(caller, session, draft)
    return response