from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def upsert_message(
    session: AsyncSession,
    *,
    user_id: str,
    chat_id: str,
    provider_message_id: str,
    from_address: str | None,
    body_text: str,
    received_at: datetime,
) -> tuple[UUID, bool]:
    mid = uuid4()
    result = await session.execute(
        text(
            """
            INSERT INTO teams_messages (
                user_id, message_id, chat_id, provider_message_id,
                from_address, body_text, received_at, read, agent_status
            ) VALUES (
                :uid, :mid, :chat_id, :pmid, :from_a, :body, :recv, false, 'none'
            )
            ON CONFLICT (user_id, chat_id, provider_message_id) DO NOTHING
            RETURNING message_id
            """
        ),
        {
            'uid': user_id,
            'mid': mid,
            'chat_id': chat_id,
            'pmid': provider_message_id,
            'from_a': from_address,
            'body': body_text,
            'recv': received_at,
        },
    )
    inserted = result.scalar_one_or_none()
    if inserted:
        return UUID(str(inserted)), True
    sel = await session.execute(
        text(
            'SELECT message_id FROM teams_messages WHERE user_id = :uid AND chat_id = :chat_id AND provider_message_id = :pmid'
        ),
        {'uid': user_id, 'chat_id': chat_id, 'pmid': provider_message_id},
    )
    existing = sel.scalar_one()
    return UUID(str(existing)), False


async def set_agent_status(
    session: AsyncSession, user_id: str, message_id: UUID, status: str
) -> None:
    await session.execute(
        text('UPDATE teams_messages SET agent_status = :st WHERE user_id = :uid AND message_id = :mid'),
        {'st': status, 'uid': user_id, 'mid': message_id},
    )


async def get_message(session: AsyncSession, user_id: str, message_id: UUID) -> dict | None:
    result = await session.execute(
        text(
            'SELECT message_id, chat_id, provider_message_id, from_address, body_text, received_at, agent_status '
            'FROM teams_messages WHERE user_id = :uid AND message_id = :mid AND deleted_at IS NULL'
        ),
        {'uid': user_id, 'mid': message_id},
    )
    row = result.mappings().first()
    return dict(row) if row else None


async def list_messages(
    session: AsyncSession,
    user_id: str,
    *,
    chat_id: str | None,
    agent_status: str | None,
    page: int,
    page_size: int,
) -> tuple[list[dict], int]:
    filters = ['user_id = :uid', 'deleted_at IS NULL']
    params: dict = {'uid': user_id, 'limit': page_size, 'offset': (page - 1) * page_size}
    if chat_id:
        filters.append('chat_id = :chat_id')
        params['chat_id'] = chat_id
    if agent_status:
        filters.append('agent_status = :st')
        params['st'] = agent_status
    where = ' AND '.join(filters)
    rows = await session.execute(
        text(
            f'SELECT message_id, chat_id, provider_message_id, from_address, body_text, received_at, agent_status '
            f'FROM teams_messages WHERE {where} ORDER BY received_at DESC LIMIT :limit OFFSET :offset'
        ),
        params,
    )
    items = [dict(r) for r in rows.mappings().all()]
    count = await session.execute(text(f'SELECT COUNT(*) FROM teams_messages WHERE {where}'), params)
    return items, int(count.scalar_one())
