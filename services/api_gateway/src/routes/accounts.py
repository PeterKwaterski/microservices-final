from fastapi import APIRouter, Depends, HTTPException, Query

from middleware.authentication import get_current_user
from schemas.accounts import (
    ConnectionListResponse,
    ProviderAuthorizeResponse,
    RevokeConnectionResponse,
)
from schemas.emails import UserContext
from services.accounts_gateway import (
    disconnect_account,
    finish_provider_callback,
    retrieve_connections,
    start_provider_authorize,
)

router = APIRouter()
protected = APIRouter(prefix='/accounts', tags=['accounts'], dependencies=[Depends(get_current_user)])
public_callback = APIRouter(prefix='/accounts', tags=['accounts'])

SUPPORTED_PROVIDERS = {'google', 'microsoft', 'github'}

router.include_router(protected)
router.include_router(public_callback)


@protected.delete('/{mailbox_email}', response_model=RevokeConnectionResponse)
async def delete_account(
    mailbox_email: str,
    current_user: UserContext = Depends(get_current_user),
):
    return await disconnect_account(current_user, mailbox_email)


@protected.get('')
async def list_accounts(
    current_user: UserContext = Depends(get_current_user),
) -> ConnectionListResponse:
    return await retrieve_connections(current_user)


@protected.get('/{provider}/authorize', response_model=ProviderAuthorizeResponse)
async def authorize_account(
    provider: str,
    current_user: UserContext = Depends(get_current_user),
    backfill_max_messages: int | None = Query(default=None, ge=1, le=500),
):
    if provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(status_code=404, detail='Unsupported provider')
    try:
        authorize_url = await start_provider_authorize(
            current_user,
            provider,
            backfill_max_messages=backfill_max_messages,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    return ProviderAuthorizeResponse(authorize_url=authorize_url)


@public_callback.get('/{provider}/callback')
async def oauth_callback(
    provider: str,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    if provider not in SUPPORTED_PROVIDERS:
        raise HTTPException(status_code=404, detail='Unsupported provider')
    return await finish_provider_callback(provider, code, state, error)
