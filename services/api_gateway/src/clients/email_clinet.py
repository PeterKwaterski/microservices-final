import httpx
from pydantic import ValidationError

from config import EMAIL_SERVICE_URL, TIMEOUT
from exceptions import UpstreamEmailError
from schemas.emails import CreateDraftRequest, DraftResponse, EmailDetail, EmailListResponse, SendDraftResponse, ThreadResponse


async def get_emails(headers: dict, page: int, page_size: int, folder=None, query=None) -> EmailListResponse:
    params = {'page': page, 'page_size': page_size}
    if folder is not None:
        params['folder'] = folder
    if query is not None:
        params['query'] = query
    try:
        async with httpx.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=httpx.Timeout(TIMEOUT)) as client:
            response = await client.get('/emails', params=params, headers=headers)
            response.raise_for_status()
            return EmailListResponse.model_validate(response.json())
    except httpx.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx.TimeoutException:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e

async def get_email(headers: dict, email_id: str) -> EmailDetail:
    params = {'email_id': email_id}
    try:
        async with httpx.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=httpx.Timeout(TIMEOUT)) as client:
            response = await client.get('/email', params=params, headers=headers)
            response.raise_for_status()
            return EmailDetail.model_validate(response.json())
    except httpx.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx.TimeoutException:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e

async def get_email_thread(headers: dict, email_id: str) -> ThreadResponse:
    params = {'email_id': email_id}
    try:
        async with httpx.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=httpx.Timeout(TIMEOUT)) as client:
            response = await client.get('/thread', params=params, headers=headers)
            response.raise_for_status()
            return EmailDetail.model_validate(response.json())
    except httpx.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx.TimeoutException:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e

def create_draft(headers: dict, body: CreateDraftRequest) -> DraftResponse:
    pass

async def send_draft(headers: dict, draft_id: str, body: dict=None) -> SendDraftResponse:
    params = {'draft_id': draft_id}
    if body is not None:
        params['body'] = body
    try:
        async with httpx.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=httpx.Timeout(TIMEOUT)) as client:
            response = await client.get('/draft/send', params=params, headers=headers)
            response.raise_for_status()
            return EmailDetail.model_validate(response.json())
    except httpx.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx.TimeoutException:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e