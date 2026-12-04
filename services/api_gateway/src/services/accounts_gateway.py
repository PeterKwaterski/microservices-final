from fastapi import HTTPException
from fastapi.responses import RedirectResponse

from clients.connections_client import list_connections, register_connection, revoke_connection
from exceptions import UpstreamEmailError, code_status_map
from oauth.provider_oauth import (
    OAuthTokenBundle,
    Provider,
    build_authorize_url,
    create_oauth_state,
    exchange_code,
    parse_oauth_state,
)
from schemas.accounts import (
    ConnectionListResponse,
    RegisterConnectionPayload,
    RegisterConnectionResponse,
    RevokeConnectionResponse,
)
from schemas.emails import UserContext


def outbound_headers(user: UserContext) -> dict[str, str]:
    headers = {
        'X-User-Id': user.user_id,
        'X-User-Email': user.email,
        'Authorization': f'Bearer {user.access_token}',
    }
    if user.scopes:
        headers['X-User-Scopes'] = user.scopes
    return headers


def outbound_headers_from_state(user_id: str, mailbox_email: str | None = None) -> dict[str, str]:
    headers = {'X-User-Id': user_id}
    if mailbox_email:
        headers['X-User-Email'] = mailbox_email
    return headers


def get_fastapi_status(status_code: int):
    return code_status_map[status_code]


async def start_provider_authorize(user: UserContext, provider: Provider) -> RedirectResponse:
    state = create_oauth_state(user.user_id, provider)
    url = build_authorize_url(provider, state)
    return RedirectResponse(url=url, status_code=302)


def token_bundle_to_payload(provider: Provider, bundle: OAuthTokenBundle) -> RegisterConnectionPayload:
    if not bundle.mailbox_email:
        raise HTTPException(status_code=502, detail='Provider profile did not include mailbox email')
    return RegisterConnectionPayload(
        provider=provider,
        mailbox_email=bundle.mailbox_email,
        refresh_token=bundle.refresh_token,
        access_token=bundle.access_token,
        access_token_expires_at=bundle.access_token_expires_at,
        provider_account_id=bundle.provider_account_id,
    )


async def finish_provider_callback(
    provider: Provider,
    code: str | None,
    state: str | None,
    error: str | None = None,
) -> RegisterConnectionResponse:
    if error:
        raise HTTPException(status_code=400, detail=f'OAuth error: {error}')
    if not code or not state:
        raise HTTPException(status_code=400, detail='Missing OAuth code or state')
    try:
        state_payload = parse_oauth_state(state)
    except ValueError as e:
        raise HTTPException(status_code=400, detail='Invalid OAuth state') from e
    if state_payload.get('provider') != provider:
        raise HTTPException(status_code=400, detail='OAuth provider mismatch')

    user_id = state_payload['user_id']
    bundle = await exchange_code(provider, code)
    headers = outbound_headers_from_state(user_id, bundle.mailbox_email)
    payload = token_bundle_to_payload(provider, bundle)
    try:
        return await register_connection(headers, payload)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def disconnect_account(user: UserContext, mailbox_email: str) -> RevokeConnectionResponse:
    headers = outbound_headers(user)
    try:
        return await revoke_connection(headers, mailbox_email)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def retrieve_connections(user: UserContext) -> ConnectionListResponse:
    headers = outbound_headers(user)
    try:
        return await list_connections(headers)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e