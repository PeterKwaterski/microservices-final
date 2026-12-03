from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from middleware.internal_auth import CallerContext, require_caller
from db.session import get_db
from schemas.emails import EmailDetail, EmailListResponse, ThreadResponse
from services.email_service import retrieve_emails, retrieve_email, retrieve_thread

router = APIRouter()
public = APIRouter(prefix='/emails', tags=['emails'])
protected = APIRouter(tags=['emails'], dependencies=[Depends(require_caller)])

router.include_router(public)
router.include_router(protected)

@public.get('/health')
async def health():
    return {'status': 'healthy'}

@protected.get('/emails', response_model=EmailListResponse)
async def get_emails(
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
    page: int = 1,
    page_size: int = 20,
    folder: str | None = None,
    query: str | None = None,
):
    return await retrieve_emails(caller, session, page, page_size, folder, query)

@protected.get('/email', response_model=EmailDetail)
async def get_email(
    email_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await retrieve_email(caller, session, email_id)

@protected.get('/thread', response_model=ThreadResponse)
async def get_thread(
    email_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await retrieve_thread(caller, session, email_id)