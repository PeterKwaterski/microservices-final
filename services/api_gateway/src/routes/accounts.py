from fastapi import APIRouter, Depends

from middleware.authentication import get_current_user
from schemas.accounts import ConnectionListResponse, RegisterConnectionResponse, RevokeConnectionResponse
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


@protected.get('/{provider}/authorize')
async def authorize_account(
    provider: str,
    current_user: UserContext = Depends(get_current_user),
):
    if provider not in {'google', 'microsoft'}:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail='Unsupported provider')
    return await start_provider_authorize(current_user, provider)


@public_callback.get('/{provider}/callback', response_model=RegisterConnectionResponse)
async def oauth_callback(
    provider: str,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    if provider not in {'google', 'microsoft'}:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail='Unsupported provider')
    return await finish_provider_callback(provider, code, state, error)