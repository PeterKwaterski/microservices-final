from urllib.parse import urlencode

from fastapi import HTTPException
from fastapi.responses import RedirectResponse

from clients.connections_client import list_connections, register_connection, revoke_connection
from clients.email_clinet import list_mail_connections
from config import FRONTEND_URL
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
    ConnectionSummary,
    RegisterConnectionPayload,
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


def accounts_page_redirect(**params: str) -> str:
    base = (FRONTEND_URL or 'http://localhost:3000').rstrip('/')
    query = urlencode({k: v for k, v in params.items() if v})
    path = f'{base}/settings/accounts'
    return f'{path}?{query}' if query else path


def clamp_backfill_max_messages(value: int | None) -> int | None:
    if value is None:
        return None
    return max(1, min(500, int(value)))


async def start_provider_authorize(
    user: UserContext,
    provider: Provider,
    *,
    backfill_max_messages: int | None = None,
) -> str:
    state = create_oauth_state(
        user.user_id,
        provider,
        backfill_max_messages=clamp_backfill_max_messages(backfill_max_messages),
    )
    return build_authorize_url(provider, state)


def token_bundle_to_payload(
    provider: Provider,
    bundle: OAuthTokenBundle,
    *,
    backfill_max_messages: int | None = None,
) -> RegisterConnectionPayload:
    if not bundle.mailbox_email:
        raise HTTPException(status_code=502, detail='Provider profile did not include account id')
    mailbox = bundle.mailbox_email if '@' in bundle.mailbox_email else None
    return RegisterConnectionPayload(
        provider=provider,
        mailbox_email=mailbox or f'{bundle.mailbox_email}@users.noreply.github.com',
        account_key=bundle.mailbox_email,
        refresh_token=bundle.refresh_token,
        access_token=bundle.access_token,
        access_token_expires_at=bundle.access_token_expires_at,
        provider_account_id=bundle.provider_account_id,
        backfill_max_messages=clamp_backfill_max_messages(backfill_max_messages),
    )


async def finish_provider_callback(
    provider: Provider,
    code: str | None,
    state: str | None,
    error: str | None = None,
) -> RedirectResponse:
    if error:
        return RedirectResponse(
            accounts_page_redirect(error=f'oauth_{error}'), status_code=302
        )
    if not code or not state:
        return RedirectResponse(
            accounts_page_redirect(error='missing_oauth_params'), status_code=302
        )
    try:
        state_payload = parse_oauth_state(state)
    except ValueError:
        return RedirectResponse(
            accounts_page_redirect(error='invalid_oauth_state'), status_code=302
        )
    if state_payload.get('provider') != provider:
        return RedirectResponse(
            accounts_page_redirect(error='oauth_provider_mismatch'), status_code=302
        )

    user_id = state_payload['user_id']
    raw_backfill_max = state_payload.get('backfill_max_messages')
    state_backfill_max = (
        clamp_backfill_max_messages(int(raw_backfill_max))
        if raw_backfill_max is not None
        else None
    )
    try:
        bundle = await exchange_code(provider, code)
    except HTTPException as e:
        return RedirectResponse(
            accounts_page_redirect(error=str(e.detail)), status_code=302
        )
    headers = outbound_headers_from_state(user_id, bundle.mailbox_email)
    try:
        payload = token_bundle_to_payload(
            provider,
            bundle,
            backfill_max_messages=state_backfill_max,
        )
    except HTTPException as e:
        return RedirectResponse(
            accounts_page_redirect(error=str(e.detail)), status_code=302
        )
    try:
        result = await register_connection(headers, payload)
    except UpstreamEmailError as e:
        return RedirectResponse(
            accounts_page_redirect(error=e.message), status_code=302
        )
    return RedirectResponse(
        accounts_page_redirect(
            connected=result.mailbox_email,
            provider=provider,
        ),
        status_code=302,
    )


async def disconnect_account(user: UserContext, mailbox_email: str) -> RevokeConnectionResponse:
    headers = outbound_headers(user)
    try:
        return await revoke_connection(headers, mailbox_email)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e


async def retrieve_connections(user: UserContext) -> ConnectionListResponse:
    headers = outbound_headers(user)
    try:
        broker = await list_connections(headers)
    except UpstreamEmailError as e:
        raise HTTPException(status_code=get_fastapi_status(e.status_code), detail=e.message) from e

    try:
        mail_rows = await list_mail_connections(headers)
    except UpstreamEmailError:
        return broker

    mail_by_mailbox = {
        str(row.mailbox_email).strip().lower(): row for row in mail_rows.items
    }
    merged: list[ConnectionSummary] = []
    for item in broker.items:
        mail_meta = mail_by_mailbox.get(str(item.mailbox_email).strip().lower())
        merged.append(
            item.model_copy(
                update={
                    'backfill_completed_at': mail_meta.backfill_completed_at
                    if mail_meta
                    else None,
                    'backfill_error': mail_meta.backfill_error if mail_meta else None,
                    'backfill_max_messages': mail_meta.backfill_max_messages
                    if mail_meta
                    else None,
                    'backfill_imported_count': mail_meta.backfill_imported_count
                    if mail_meta
                    else 0,
                    'backfill_target_count': mail_meta.backfill_target_count
                    if mail_meta
                    else None,
                }
            )
        )
    return ConnectionListResponse(items=merged)
