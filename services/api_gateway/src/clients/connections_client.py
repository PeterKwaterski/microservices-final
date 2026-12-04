import httpx2
from pydantic import ValidationError

from config import EMAIL_SERVICE_URL, TIMEOUT
from exceptions import UpstreamEmailError
from schemas.accounts import (
    ConnectionListResponse,
    RegisterConnectionPayload,
    RegisterConnectionResponse,
    RevokeConnectionResponse,
)


def client_timeout() -> httpx2.Timeout:
    seconds = float(TIMEOUT) if TIMEOUT is not None else 5.0
    return httpx2.Timeout(seconds)


async def register_connection(
    headers: dict,
    body: RegisterConnectionPayload,
) -> RegisterConnectionResponse:
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.post(
                '/connections',
                json=body.model_dump(mode='json'),
                headers=headers,
            )
            response.raise_for_status()
            return RegisterConnectionResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e


async def list_connections(headers: dict) -> ConnectionListResponse:
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.get('/connections', headers=headers)
            response.raise_for_status()
            return ConnectionListResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e


async def revoke_connection(headers: dict, mailbox_email: str) -> RevokeConnectionResponse:
    try:
        async with httpx2.AsyncClient(base_url=EMAIL_SERVICE_URL, timeout=client_timeout()) as client:
            response = await client.delete(f'/connections/{mailbox_email}', headers=headers)
            response.raise_for_status()
            return RevokeConnectionResponse.model_validate(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(f'Email service error: {detail}', e.response.status_code) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Email service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Email service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from email service', status_code=502) from e