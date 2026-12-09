import logging

from clients.connection_broker import fetch_tokens
from config import WEBHOOK_PUBLIC_BASE_URL
from db.session import factory, init_db
from providers import microsoft_chat
from sqlalchemy import text

logger = logging.getLogger(__name__)


async def ensure_teams_subscriptions() -> None:
    if not WEBHOOK_PUBLIC_BASE_URL:
        return
    await init_db()
    assert factory is not None
    notification_url = f'{WEBHOOK_PUBLIC_BASE_URL.rstrip("/")}/webhooks/microsoft/teams'
    async with factory() as session:
        result = await session.execute(text('SELECT DISTINCT user_id, account_key FROM teams_chats'))
        pairs = [(r[0], r[1]) for r in result.all()]
    for user_id, account_key in pairs:
        try:
            bundle = await fetch_tokens(user_id, account_key)
            token = await microsoft_chat.access_token(bundle.refresh_token)
            sub = await microsoft_chat.create_chat_subscription(
                token, notification_url, client_state=f'{user_id}:{account_key}'
            )
            logger.info('teams subscription user=%s id=%s', user_id, sub.get('id'))
        except Exception:
            logger.exception('teams subscription failed user=%s', user_id)
