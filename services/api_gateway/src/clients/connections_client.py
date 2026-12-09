import httpx2
from pydantic import ValidationError

from config import CONNECTION_SERVICE_URL, TIMEOUT
from exceptions import UpstreamEmailError
from schemas.accounts import (
    ConnectionListResponse,
    ConnectionSummary,
    RegisterConnectionPayload,
    RegisterConnectionResponse,
    RevokeConnectionResponse,
)
from clients.http_pool import pooled_client


def client_timeout() -> httpx2.Timeout:
    seconds = float(TIMEOUT) if TIMEOUT is not None else 5.0
    return httpx2.Timeout(seconds)


def _map_register(data: dict) -> RegisterConnectionResponse:
    mailbox = data.get('mailbox_email') or data.get('account_key')
    return RegisterConnectionResponse(
        mailbox_email=mailbox,
        provider=data['provider'],
        status=data['status'],
        provider_account_id=data.get('provider_account_id'),
        capabilities=data.get('capabilities', []),
        backfill_status=data.get('backfill_status', 'started'),
    )


def _map_list(data: dict) -> ConnectionListResponse:
    items = []
    for row in data.get('items', []):
        mailbox = row.get('mailbox_email') or row.get('account_key')
        items.append(
            ConnectionSummary(
                mailbox_email=mailbox,
                provider=row['provider'],
                status=row['status'],
                provider_account_id=row.get('provider_account_id'),
                capabilities=row.get('capabilities', []),
            )
        )
    return ConnectionListResponse(items=items)


async def register_connection(
    headers: dict,
    body: RegisterConnectionPayload,
) -> RegisterConnectionResponse:
    payload = body.model_dump(mode='json', exclude_none=True)
    if body.account_key:
        payload['account_key'] = body.account_key
    try:
        async with pooled_client(
            base_url=CONNECTION_SERVICE_URL, timeout=client_timeout()
        ) as client:
            response = await client.post('/connections', json=payload, headers=headers)
            response.raise_for_status()
            return _map_register(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(
            f'Connection service error: {detail}', e.response.status_code
        ) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Connection service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Connection service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from connection service', status_code=502) from e


async def list_connections(headers: dict) -> ConnectionListResponse:
    try:
        async with pooled_client(
            base_url=CONNECTION_SERVICE_URL, timeout=client_timeout()
        ) as client:
            response = await client.get('/connections', headers=headers)
            response.raise_for_status()
            return _map_list(response.json())
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(
            f'Connection service error: {detail}', e.response.status_code
        ) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Connection service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Connection service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from connection service', status_code=502) from e


async def revoke_connection(headers: dict, mailbox_email: str) -> RevokeConnectionResponse:
    key = mailbox_email.strip()
    try:
        async with pooled_client(
            base_url=CONNECTION_SERVICE_URL, timeout=client_timeout()
        ) as client:
            response = await client.delete(f'/connections/{key}', headers=headers)
            response.raise_for_status()
            data = response.json()
            return RevokeConnectionResponse(
                mailbox_email=data.get('account_key', key),
                status=data.get('status', 'revoked'),
            )
    except httpx2.HTTPStatusError as e:
        detail = e.response.text or str(e)
        raise UpstreamEmailError(
            f'Connection service error: {detail}', e.response.status_code
        ) from e
    except httpx2.TimeoutException as e:
        raise UpstreamEmailError('Connection service timed out', status_code=504) from e
    except httpx2.RequestError as e:
        raise UpstreamEmailError(f'Connection service unavailable: {e}', status_code=503) from e
    except ValidationError as e:
        raise UpstreamEmailError('Invalid response from connection service', status_code=502) from e
