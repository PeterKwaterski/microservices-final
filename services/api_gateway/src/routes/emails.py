from fastapi import APIRouter, Body, Depends

from middleware.authentication import get_current_user
from services.email_gateway import (
    request_draft_creation,
    request_draft_sending,
    retrieve_draft,
    retrieve_draft_by_thread,
    retrieve_draft_send_status,
    retrieve_email,
    retrieve_emails,
    retrieve_thread,
)
from schemas.emails import (
    DraftDetailResponse,
    DraftResponse,
    DraftSendOverrides,
    DraftSendStatusResponse,
    EmailListResponse,
    GenerateDraftRequest,
    SendDraftResponse,
    UserContext,
)

router = APIRouter()
public = APIRouter(prefix='/emails', tags=['emails'])
protected = APIRouter(prefix='/emails', tags=['emails'], dependencies=[Depends(get_current_user)])

router.include_router(public)
router.include_router(protected)

@public.get('/health')
async def health():
    return {'status': 'healthy'}

@protected.get('/', response_model=EmailListResponse)
async def get_emails(
    current_user: UserContext = Depends(get_current_user),
    page: int = 1,
    page_size: int = 20,
    folder: str | None = None,
    folder_semantic: str | None = None,
    mailbox_email: str | None = None,
    query: str | None = None,
):
    return await retrieve_emails(
        current_user,
        page,
        page_size,
        folder,
        query,
        mailbox_email=mailbox_email,
        folder_semantic=folder_semantic,
    )
    

@protected.post('/drafts', response_model=DraftResponse)
async def create_draft(
    body: GenerateDraftRequest,
    current_user: UserContext = Depends(get_current_user),
):
    return await request_draft_creation(current_user, body)


@protected.get('/drafts/by-thread', response_model=DraftDetailResponse)
async def get_draft_by_thread(
    thread_id: str,
    current_user: UserContext = Depends(get_current_user),
):
    return await retrieve_draft_by_thread(current_user, thread_id)


@protected.get('/drafts/{draft_id}', response_model=DraftDetailResponse)
async def get_draft(
    draft_id: str,
    current_user: UserContext = Depends(get_current_user),
):
    return await retrieve_draft(current_user, draft_id)


@protected.get('/drafts/{draft_id}/send-status', response_model=DraftSendStatusResponse)
async def draft_send_status(
    draft_id: str,
    current_user: UserContext = Depends(get_current_user),
):
    return await retrieve_draft_send_status(current_user, draft_id)


@protected.get('/{id}')
async def get_email(id: str, current_user: UserContext=Depends(get_current_user)):
    email = await retrieve_email(current_user, id)
    return email

@protected.get('/{id}/thread')
async def get_email_thread(id: str, current_user: UserContext=Depends(get_current_user)):
    email_thread = await retrieve_thread(current_user, id)
    return email_thread

@protected.post('/drafts/{draft_id}/send', response_model=SendDraftResponse, status_code=202)
async def send_draft(
    draft_id: str,
    current_user: UserContext = Depends(get_current_user),
    overrides: DraftSendOverrides | None = Body(None),
):
    return await request_draft_sending(current_user, draft_id, overrides)