import logging

from sqlalchemy import text

from clients.connection_broker import fetch_tokens
from db.session import factory, init_db
from providers import microsoft_chat
from services.ingest import ingest_chat_messages

logger = logging.getLogger(__name__)


async def run_teams_delta_sweep() -> None:
    await init_db()
    assert factory is not None
    async with factory() as session:
        result = await session.execute(
            text('SELECT DISTINCT user_id, account_key FROM teams_chats')
        )
        pairs = [(r[0], r[1]) for r in result.all()]
    for user_id, account_key in pairs:
        try:
            bundle = await fetch_tokens(user_id, account_key)
            token = await microsoft_chat.access_token(bundle.refresh_token)
            chats = await microsoft_chat.list_chats(token)
            async with factory() as session:
                for chat in chats[:15]:
                    chat_id = chat.get('id')
                    if not chat_id:
                        continue
                    messages = await microsoft_chat.list_messages(token, chat_id, top=10)
                    await ingest_chat_messages(
                        session,
                        user_id=user_id,
                        account_key=account_key,
                        chat_id=chat_id,
                        graph_messages=messages,
                    )
                await session.commit()
        except Exception:
            logger.exception('teams delta failed user=%s', user_id)
