import httpx2
from pydantic import ValidationError

from config import DRAFT_GENERATION_TIMEOUT, EMAIL_SERVICE_URL, TIMEOUT
from exceptions import UpstreamEmailError
from schemas.emails import (
    DraftDetailResponse,
    DraftResponse,
    DraftSendOverrides,
    DraftSendStatusResponse,
    EmailDetail,
    EmailListResponse,
    GenerateDraftRequest,
    SendDraftResponse,
    ThreadResponse,
)


def client_timeout() -> httpx2.Timeout:
    seconds = float(TIMEOUT) if TIMEOUT is not None else 5.0
    return httpx2.Timeout(seconds)


def draft_creation_timeout() -> httpx2.Timeout:
    return httpx2.Timeout(DRAFT_GENERATION_TIMEOUT)


async def get_emails(
    headers: dict,
    page: int,
    page_size: int,
    folder=None,
    query=None,
    *,
    mailbox_email=None,
    folder_semantic=None,
) -> EmailListResponse:
    params = {'page': page, 'page_size': page_size}
    if folder is not None:
        params['folder'] = folder
    if folder_semantic is not None:
        params['folder_semantic'] = folder_semantic
    if mailbox_email is not None:
        params['mailbox_email'] = mailbox_email
    if query is not None:
        params['query'] = query
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.get('/emails', params=params, headers=headers)
            response.raise_for_status()
            return EmailListResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e

async def get_email(headers: dict, email_id: str) -> EmailDetail:
    params = {'email_id': email_id}
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.get('/email', params=params, headers=headers)
            response.raise_for_status()
            return EmailDetail.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e

async def get_email_thread(headers: dict, email_id: str) -> ThreadResponse:
    params = {'email_id': email_id}
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.get('/thread', params=params, headers=headers)
            response.raise_for_status()
            return ThreadResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e

async def get_draft_by_thread(headers: dict, thread_id: str) -> DraftDetailResponse:
    params = {'thread_id': thread_id}
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.get('/draft/by-thread', params=params, headers=headers)
            response.raise_for_status()
            return DraftDetailResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e


async def get_draft(headers: dict, draft_id: str) -> DraftDetailResponse:
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.get(f'/draft/{draft_id}', headers=headers)
            response.raise_for_status()
            return DraftDetailResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e


async def get_draft_send_status(headers: dict, draft_id: str) -> DraftSendStatusResponse:
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.get(f'/draft/{draft_id}/send-status', headers=headers)
            response.raise_for_status()
            return DraftSendStatusResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e


async def create_draft(headers: dict, body: GenerateDraftRequest) -> DraftResponse:
    try:
        async with httpx2.AsyncClient(
            base_url=EMAIL_SERVICE_URL,
            timeout=draft_creation_timeout(),
        ) as client:
            response = await client.post(
                '/draft/create',
                json=body.model_dump(mode='json'),
                headers=headers,
            )
            response.raise_for_status()
            return DraftResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e


async def send_draft(
    headers: dict,
    draft_id: str,
    overrides: DraftSendOverrides | None = None,
) -> SendDraftResponse:
    params = {'draft_id': draft_id}
    request_kwargs: dict = {'params': params, 'headers': headers}
    if overrides is not None:
        payload = overrides.model_dump(exclude_none=True)
        if payload:
            request_kwargs['json'] = payload
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.post('/draft/send', **request_kwargs)
            response.raise_for_status()
            return SendDraftResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e