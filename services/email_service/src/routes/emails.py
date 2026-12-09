from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from middleware.internal_auth import CallerContext, require_caller, require_user_action
from db.session import get_db
from schemas.emails import (
    DeleteMessageResponse,
    EmailDetail,
    EmptyFolderResponse,
    EmailListResponse,
    MoveMessageRequest,
    MoveMessageResponse,
    ThreadResponse,
)
from services.email_service import (
    retrieve_email,
    retrieve_emails,
    retrieve_thread,
    retrieve_thread_by_thread_id,
)
from services.delete_service import delete_message, empty_junk
from services.move_service import move_message_by_category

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
    folder_semantic: str | None = None,
    mailbox_email: str | None = None,
    query: str | None = None,
):
    return await retrieve_emails(
        caller,
        session,
        page,
        page_size,
        folder,
        query,
        mailbox_email=mailbox_email,
        folder_semantic=folder_semantic,
    )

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


@protected.get('/thread-by-id', response_model=ThreadResponse)
async def get_thread_by_id(
    thread_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await retrieve_thread_by_thread_id(caller, session, thread_id)


@protected.delete(
    '/emails/junk',
    response_model=EmptyFolderResponse,
    dependencies=[Depends(require_user_action)],
)
async def empty_junk_folder(
    mailbox_email: str | None = None,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await empty_junk(caller, session, mailbox_email=mailbox_email)


@protected.delete(
    '/emails/{email_id}',
    response_model=DeleteMessageResponse,
    dependencies=[Depends(require_user_action)],
)
async def delete_email(
    email_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await delete_message(caller, session, email_id)


@protected.post('/emails/{email_id}/move', response_model=MoveMessageResponse)
async def move_email(
    email_id: UUID,
    body: MoveMessageRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await move_message_by_category(caller, session, email_id, body.category)
