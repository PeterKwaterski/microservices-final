import logging

from db.session import factory, init_db
from providers import microsoft_chat
from services.ingest import ingest_chat_messages
from clients.connection_broker import fetch_tokens
from sqlalchemy import text

logger = logging.getLogger(__name__)


async def handle_connection_changed(payload: dict) -> None:
    caps = payload.get('capabilities') or []
    if 'teams_chat' not in caps:
        return
    user_id = payload.get('user_id')
    account_key = (payload.get('account_key') or payload.get('mailbox_email') or '').lower()
    event = payload.get('event', 'linked')
    if not user_id or not account_key:
        return
    if event == 'unlinked':
        return
    await init_db()
    assert factory is not None
    bundle = await fetch_tokens(user_id, account_key)
    token = await microsoft_chat.access_token(bundle.refresh_token)
    chats = await microsoft_chat.list_chats(token)
    async with factory() as session:
        for chat in chats:
            chat_id = chat.get('id')
            if not chat_id:
                continue
            await session.execute(
                text(
                    """
                    INSERT INTO teams_chats (user_id, chat_id, account_key, topic, chat_type, last_message_at)
                    VALUES (:uid, :cid, :ak, :topic, :ctype, now())
                    ON CONFLICT (user_id, chat_id) DO UPDATE SET topic = EXCLUDED.topic, chat_type = EXCLUDED.chat_type
                    """
                ),
                {
                    'uid': user_id,
                    'cid': chat_id,
                    'ak': account_key,
                    'topic': chat.get('topic'),
                    'ctype': chat.get('chatType'),
                },
            )
            messages = await microsoft_chat.list_messages(token, chat_id, top=25)
            await ingest_chat_messages(
                session, user_id=user_id, account_key=account_key, chat_id=chat_id, graph_messages=messages
            )
        await session.commit()
    logger.info('teams backfill done user=%s chats=%s', user_id, len(chats))
