import logging

from config import BACKFILL_MAX_MESSAGES
from db.session import async_session_factory
from providers.registry import get_mail_provider
from repositories.connections_repo import get_connection, set_backfill_completed
from services.ingest_pipeline import apply_ingested_message
from worker.jobs.common import make_token_update_callback

logger = logging.getLogger(__name__)


async def run_backfill_for_mailbox(user_id: str, mailbox_email: str) -> None:
    async with async_session_factory() as session:
        try:
            connection_row = await get_connection(session, user_id, mailbox_email)
            if connection_row is None:
                logger.warning('backfill skipped unknown connection user=%s mailbox=%s', user_id, mailbox_email)
                return

            connection = connection_row.connection
            tokens = connection_row.tokens
            provider = get_mail_provider(connection.provider)
            on_token_update = make_token_update_callback(session, connection)

            async for message in provider.backfill_mailbox(
                mailbox_email=mailbox_email,
                refresh_token=tokens.refresh_token,
                access_token=tokens.access_token,
                access_token_expires_at=tokens.access_token_expires_at,
                on_token_update=on_token_update,
                max_messages=BACKFILL_MAX_MESSAGES,
            ):
                await apply_ingested_message(
                    session,
                    user_id=user_id,
                    mailbox_email=mailbox_email,
                    provider=connection.provider,
                    message=message,
                    source='backfill',
                )
                await session.commit()

            await set_backfill_completed(session, connection, error=None)
            await session.commit()
        except Exception as e:
            logger.exception('backfill failed user=%s mailbox=%s', user_id, mailbox_email)
            await session.rollback()
            connection_row = await get_connection(session, user_id, mailbox_email)
            if connection_row is not None:
                await set_backfill_completed(session, connection_row.connection, error=str(e))
                await session.commit()