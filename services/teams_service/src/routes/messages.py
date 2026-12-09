from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller
from repositories import messages_repo

router = APIRouter(dependencies=[Depends(require_caller)])


class MessageListResponse(BaseModel):
    items: list[dict]
    total: int
    page: int
    page_size: int


class AgentStatusRequest(BaseModel):
    status: str


@router.get('/teams/messages', response_model=MessageListResponse)
async def list_messages_route(
    page: int = 1,
    page_size: int = 30,
    chat_id: str | None = None,
    agent_status: str | None = None,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    items, total = await messages_repo.list_messages(
        session,
        caller.user_id,
        chat_id=chat_id,
        agent_status=agent_status,
        page=page,
        page_size=page_size,
    )
    for item in items:
        item['message_id'] = str(item['message_id'])
    return MessageListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get('/teams/messages/{message_id}')
async def get_message_route(
    message_id: UUID,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    row = await messages_repo.get_message(session, caller.user_id, message_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Not found')
    row['message_id'] = str(row['message_id'])
    return row


@router.post('/teams/messages/{message_id}/agent-status')
async def set_status_route(
    message_id: UUID,
    body: AgentStatusRequest,
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    if body.status not in {'none', 'needs_attention', 'draft_ready'}:
        raise HTTPException(status_code=400, detail='Invalid status')
    await messages_repo.set_agent_status(session, caller.user_id, message_id, body.status)
    return {'message_id': str(message_id), 'agent_status': body.status}
