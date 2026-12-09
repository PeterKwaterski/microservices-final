from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from schemas.connections import (
    ConnectionListResponse,
    RegisterConnectionRequest,
    RegisterConnectionResponse,
    RevokeConnectionResponse,
)
from services import connection_service as svc

router = APIRouter()
protected = APIRouter(dependencies=[Depends(require_caller)])


@protected.post('/connections', response_model=RegisterConnectionResponse)
async def create_connection(
    body: RegisterConnectionRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await svc.register_connection(caller, session, body)


@protected.get('/connections', response_model=ConnectionListResponse)
async def get_connections(
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await svc.list_user_connections(caller, session)


@protected.delete('/connections/{account_key}', response_model=RevokeConnectionResponse)
async def delete_connection(
    account_key: str,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await svc.disconnect(caller, session, account_key)


router.include_router(protected)
