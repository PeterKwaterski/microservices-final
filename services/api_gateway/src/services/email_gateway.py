from fastapi import HTTPException

from exceptions import UpstreamEmailError, code_status_map
from schemas.emails import (
    DeleteMessageResponse,
    EmptyFolderResponse,
    DraftDetailResponse,
    DraftResponse,
    DraftSendOverrides,
    DraftSendStatusResponse,
    EmailDetail,
    EmailListResponse,
    GenerateDraftRequest,
    SendDraftResponse,
    ThreadResponse,
    UserContext,
)
from clients.email_clinet import (
    create_draft,
    delete_email,
    empty_junk,
    get_draft,
    get_draft_by_thread,
    get_draft_send_status,
    get_email,
    get_email_thread,
    get_emails,
    send_draft,
)

def outbound_headers(user: UserContext) -> dict[str, str]:
    headers = {
        'X-User-Id': user.user_id,
        'X-User-Email': user.email,
        'Authorization': f'Bearer {user.access_token}',
    }
    if user.scopes:
        headers['X-User-Scopes'] = user.scopes
    return headers

def get_fastapi_status(status_code: int):
    return code_status_map[status_code]

async def retrieve_email(user: UserContext, email_id: str) -> EmailDetail:
    headers = outbound_headers(user)
    try:
        return await get_email(headers, email_id)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e

async def retrieve_emails(
    user: UserContext,
    page: int,
    page_size: int,
    folder=None,
    query=None,
    *,
    mailbox_email=None,
    folder_semantic=None,
) -> EmailListResponse:
    headers = outbound_headers(user)
    try:
        return await get_emails(
            headers,
            page,
            page_size,
            folder,
            query,
            mailbox_email=mailbox_email,
            folder_semantic=folder_semantic,
        )
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e

async def retrieve_thread(user: UserContext, email_id: str) -> ThreadResponse:
    headers = outbound_headers(user)
    try:
        return await get_email_thread(headers, email_id)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def retrieve_draft_by_thread(user: UserContext, thread_id: str) -> DraftDetailResponse:
    headers = outbound_headers(user)
    try:
        return await get_draft_by_thread(headers, thread_id)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def retrieve_draft(user: UserContext, draft_id: str) -> DraftDetailResponse:
    headers = outbound_headers(user)
    try:
        return await get_draft(headers, draft_id)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def retrieve_draft_send_status(user: UserContext, draft_id: str) -> DraftSendStatusResponse:
    headers = outbound_headers(user)
    try:
        return await get_draft_send_status(headers, draft_id)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def request_draft_creation(user: UserContext, body: GenerateDraftRequest) -> DraftResponse:
    headers = outbound_headers(user)
    try:
        return await create_draft(headers, body)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def request_draft_sending(
    user: UserContext,
    draft_id: str,
    overrides: DraftSendOverrides | None = None,
) -> SendDraftResponse:
    headers = outbound_headers(user)
    try:
        return await send_draft(headers, draft_id, overrides)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def request_email_deletion(user: UserContext, email_id: str) -> DeleteMessageResponse:
    try:
        return await delete_email(outbound_headers(user), email_id)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def request_empty_junk(user: UserContext, mailbox_email: str | None = None) -> EmptyFolderResponse:
    try:
        return await empty_junk(outbound_headers(user), mailbox_email)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e
