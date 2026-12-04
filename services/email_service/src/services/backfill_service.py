import logging
from datetime import UTC, datetime

from config import BACKFILL_MAX_MESSAGES
from db.session import async_session_factory
from providers.registry import get_mail_provider
from repositories.connections_repo import get_connection, set_backfill_completed, update_connection_tokens
from repositories.emails_repo import upsert_ingested_message
from services.ingest_hooks import MessageIngestedEvent, get_ingest_event_publisher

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

            async def on_token_update(
                *,
                access_token: str,
                access_token_expires_at: datetime | None,
                refresh_token: str | None = None,
            ) -> None:
                await update_connection_tokens(
                    session,
                    connection,
                    access_token=access_token,
                    access_token_expires_at=access_token_expires_at,
                    refresh_token=refresh_token,
                )
                await session.commit()

            async for message in provider.backfill_mailbox(
                mailbox_email=mailbox_email,
                refresh_token=tokens.refresh_token,
                access_token=tokens.access_token,
                access_token_expires_at=tokens.access_token_expires_at,
                on_token_update=on_token_update,
                max_messages=BACKFILL_MAX_MESSAGES,
            ):
                result = await upsert_ingested_message(
                    session, user_id, mailbox_email, message
                )
                if result.inserted:
                    publisher = get_ingest_event_publisher()
                    await publisher.message_ingested(
                        MessageIngestedEvent(
                            event_version=1,
                            user_id=user_id,
                            mailbox_email=mailbox_email,
                            provider=connection.provider,
                            email_id=result.email_id,
                            provider_message_id=message.provider_message_id,
                            occurred_at=datetime.now(UTC),
                            source='backfill',
                        )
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