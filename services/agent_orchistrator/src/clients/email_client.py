from uuid import UUID

import httpx2
from pydantic import ValidationError

from config import EMAIL_SERVICE_URL, TIMEOUT
from middleware.internal_auth import CallerContext
from schemas.emails import (
    AgentFailurePendingListResponse,
    AgentFailureResponse,
    AgentFailureUpsertRequest,
    DraftResponse,
    EmailDetail,
    EmailListResponse,
    GeneratedDraftContent,
    MoveMessageRequest,
    MoveMessageResponse,
    StoreDraftRequest,
    ThreadResponse,
)


class EmailClientError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def client_timeout() -> httpx2.Timeout:
    seconds = float(TIMEOUT) if TIMEOUT else 30.0
    return httpx2.Timeout(seconds)


def outbound_headers(caller: CallerContext) -> dict[str, str]:
    headers: dict[str, str] = {'X-User-Id': caller.user_id}
    if caller.email:
        headers['X-User-Email'] = caller.email
    if caller.authorization:
        headers['Authorization'] = caller.authorization
    return headers


async def list_emails(
    caller: CallerContext,
    *,
    page: int = 1,
    page_size: int = 20,
    folder_semantic: str | None = None,
    mailbox_email: str | None = None,
    query: str | None = None,
) -> EmailListResponse:
    headers = outbound_headers(caller)
    params: dict[str, str | int] = {'page': page, 'page_size': page_size}
    if folder_semantic:
        params['folder_semantic'] = folder_semantic
    if mailbox_email:
        params['mailbox_email'] = mailbox_email
    if query:
        params['query'] = query
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.get('/emails', params=params, headers=headers)
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'list emails failed', response.status_code)
        return EmailListResponse.model_validate(response.json())


async def get_email(caller: CallerContext, email_id: UUID) -> EmailDetail:
    headers = outbound_headers(caller)
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.get('/email', params={'email_id': str(email_id)}, headers=headers)
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'email fetch failed', response.status_code)
        try:
            return EmailDetail.model_validate(response.json())
        except ValidationError as e:
            raise EmailClientError('invalid email response', 502) from e


async def get_thread_by_email_id(caller: CallerContext, email_id: UUID) -> ThreadResponse:
    headers = outbound_headers(caller)
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.get('/thread', params={'email_id': str(email_id)}, headers=headers)
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'thread fetch failed', response.status_code)
        try:
            return ThreadResponse.model_validate(response.json())
        except ValidationError as e:
            raise EmailClientError('invalid thread response', 502) from e


async def get_thread(caller: CallerContext, thread_id: UUID) -> ThreadResponse:
    headers = outbound_headers(caller)
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.get('/thread-by-id', params={'thread_id': str(thread_id)}, headers=headers)
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'thread fetch failed', response.status_code)
        try:
            return ThreadResponse.model_validate(response.json())
        except ValidationError as e:
            raise EmailClientError('invalid thread response', 502) from e


async def move_email(
    caller: CallerContext,
    email_id: UUID,
    category: str,
) -> MoveMessageResponse:
    headers = outbound_headers(caller)
    body = MoveMessageRequest(category=category)
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.post(
            f'/emails/{email_id}/move',
            json=body.model_dump(),
            headers=headers,
        )
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'move failed', response.status_code)
        return MoveMessageResponse.model_validate(response.json())


async def store_draft(
    caller: CallerContext,
    thread_id: UUID,
    content: GeneratedDraftContent,
) -> DraftResponse:
    headers = outbound_headers(caller)
    body = StoreDraftRequest(thread_id=thread_id, content=content)
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.post('/draft/store', json=body.model_dump(mode='json'), headers=headers)
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'store draft failed', response.status_code)
        return DraftResponse.model_validate(response.json())


async def record_failure(
    caller: CallerContext,
    body: AgentFailureUpsertRequest,
) -> AgentFailureResponse:
    headers = outbound_headers(caller)
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.post(
            '/agent/failures',
            json=body.model_dump(mode='json'),
            headers=headers,
        )
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'record failure failed', response.status_code)
        return AgentFailureResponse.model_validate(response.json())


async def list_pending_failures(limit: int = 50) -> AgentFailurePendingListResponse:
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.get(
            '/agent/failures/pending',
            params={'limit': limit},
            headers={'X-User-Id': 'agent-orchestrator'},
        )
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'list failures failed', response.status_code)
        return AgentFailurePendingListResponse.model_validate(response.json())


async def resolve_failure(failure_id: UUID) -> None:
    async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
        response = await client.post(
            f'/agent/failures/{failure_id}/resolve',
            headers={'X-User-Id': 'agent-orchestrator'},
        )
        if response.status_code >= 400:
            raise EmailClientError(response.text or 'resolve failure failed', response.status_code)
