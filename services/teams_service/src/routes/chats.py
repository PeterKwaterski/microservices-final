from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from middleware.internal_auth import CallerContext, require_caller

router = APIRouter(dependencies=[Depends(require_caller)])


class ChatListResponse(BaseModel):
    items: list[dict]


@router.get('/teams/chats', response_model=ChatListResponse)
async def list_chats(
    caller: CallerContext = Depends(require_caller),
    session: AsyncSession = Depends(get_db),
):
    result = await session.execute(
        text(
            'SELECT chat_id, topic, chat_type, last_message_at FROM teams_chats WHERE user_id = :uid ORDER BY last_message_at DESC NULLS LAST'
        ),
        {'uid': caller.user_id},
    )
    return ChatListResponse(items=[dict(r) for r in result.mappings().all()])
