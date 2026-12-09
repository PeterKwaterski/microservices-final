import logging
from datetime import datetime

from db.session import async_session_factory, init_db
from clients.connection_broker_client import fetch_token_bundle
from repositories.connections_repo import upsert_connection

logger = logging.getLogger(__name__)


async def mirror_connection_from_broker(user_id: str, account_key: str, provider: str) -> bool:
    bundle = await fetch_token_bundle(user_id, account_key.lower())
    if bundle is None:
        logger.warning('no token bundle user=%s account=%s', user_id, account_key)
        return False
    expires = None
    if bundle.access_token_expires_at:
        try:
            expires = datetime.fromisoformat(
                bundle.access_token_expires_at.replace('Z', '+00:00')
            )
        except ValueError:
            expires = None
    await init_db()
    assert async_session_factory is not None
    async with async_session_factory() as session:
        await upsert_connection(
            session,
            user_id,
            provider,
            account_key.lower(),
            bundle.refresh_token,
            access_token=bundle.access_token,
            access_token_expires_at=expires,
        )
        await session.commit()
    return True
