from uuid import UUID

from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from schemas.emails import (
    DraftDetailResponse,
    DraftResponse,
    DraftSendOverrides,
    DraftSendStatusResponse,
    GenerateDraftRequest,
    SendDraftResponse,
    StoreDraftRequest,
)
from services.draft_service import create_draft as create_draft_service
from services.draft_service import get_draft_detail as get_draft_detail_service
from services.draft_service import get_draft_detail_for_thread as get_draft_detail_for_thread_service
from services.draft_service import get_draft_send_status as get_draft_send_status_service
from services.draft_service import send_draft as send_draft_service
from services.draft_service import store_draft as store_draft_service

router = APIRouter()
protected = APIRouter(prefix='/draft', tags=['emails'], dependencies=[Depends(require_caller)])

router.include_router(protected)


@protected.post('/create', response_model=DraftResponse)
async def create_draft(
    body: GenerateDraftRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await create_draft_service(caller, session, body)


@protected.post('/store', response_model=DraftResponse)
async def store_draft(
    body: StoreDraftRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await store_draft_service(caller, session, body.thread_id, body.content)


@protected.post('/send', response_model=SendDraftResponse, status_code=202)
async def send_draft(
    draft_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
    overrides: DraftSendOverrides | None = Body(None),
):
    return await send_draft_service(caller, session, draft_id, overrides)


@protected.get('/by-thread', response_model=DraftDetailResponse)
async def get_draft_by_thread(
    thread_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await get_draft_detail_for_thread_service(caller, session, thread_id)


@protected.get('/{draft_id}', response_model=DraftDetailResponse)
async def get_draft(
    draft_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await get_draft_detail_service(caller, session, draft_id)


@protected.get('/{draft_id}/send-status', response_model=DraftSendStatusResponse)
async def draft_send_status(
    draft_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await get_draft_send_status_service(caller, session, draft_id)
