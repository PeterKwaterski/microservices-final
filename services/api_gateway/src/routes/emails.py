from fastapi import APIRouter, Depends

from middleware.authentication import get_current_user
from services.email_gateway import retrieve_emails, retrieve_email, retrieve_thread, request_draft_sending
from schemas.emails import CreateDraftRequest, EmailListResponse, UserContext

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
    query: str | None = None,
):
    return await retrieve_emails(current_user, page, page_size, folder, query)
    

@protected.post('/drafts')
async def create_draft():
    # TODO
    pass

@protected.get('/{id}')
async def get_email(id: str, current_user: UserContext=Depends(get_current_user)):
    email = await retrieve_email(current_user, id)
    return email

@protected.get('/{id}/thread')
async def get_email_thread(id: str, current_user: UserContext=Depends(get_current_user)):
    email_thread = await retrieve_thread(current_user, id)
    return email_thread

@protected.post('/drafts/{draft_id}/send')
async def send_draft(draft_id: str, current_user: UserContext=Depends(get_current_user), overrides: CreateDraftRequest | None=None):
    sent_draft = await request_draft_sending(current_user, draft_id, overrides)
    return sent_draft