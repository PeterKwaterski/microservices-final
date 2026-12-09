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
from services.connection_service import disconnect_mailbox, list_user_connections, register_connection

router = APIRouter()
protected = APIRouter(tags=['connections'], dependencies=[Depends(require_caller)])

router.include_router(protected)


@protected.post('/connections', response_model=RegisterConnectionResponse)
async def create_connection(
    body: RegisterConnectionRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await register_connection(caller, session, body)


@protected.get('/connections', response_model=ConnectionListResponse)
async def get_connections(
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await list_user_connections(caller, session)


@protected.delete('/connections/{mailbox_email}', response_model=RevokeConnectionResponse)
async def delete_connection(
    mailbox_email: str,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    return await disconnect_mailbox(caller, session, mailbox_email)
