import logging

from sqlalchemy.ext.asyncio import AsyncSession

from config import BACKFILL_MAX_MESSAGES
from db.session import async_session_factory
from providers.registry import get_mail_provider
from repositories.connections_repo import (
    get_connection,
    record_backfill_failure_message,
    set_backfill_completed,
)
from services.ingest_pipeline import apply_ingested_message
from worker.jobs.common import (
    MailboxLockTimeout,
    mailbox_advisory_lock,
    make_token_update_callback,
)

logger = logging.getLogger(__name__)


def format_backfill_error(exc: Exception) -> str:
    message = str(exc)
    if len(message) > 600:
        message = message[:600] + '…'
    return message


async def run_backfill_for_mailbox(user_id: str, mailbox_email: str) -> None:
    mailbox_email = mailbox_email.strip().lower()
    try:
        async with async_session_factory() as session:
            async with mailbox_advisory_lock(session, user_id, mailbox_email):
                await run_backfill_locked(session, user_id, mailbox_email)
    except MailboxLockTimeout as exc:
        logger.error('backfill lock timeout user=%s mailbox=%s', user_id, mailbox_email)
        async with async_session_factory() as session:
            await record_backfill_failure_message(
                session,
                user_id,
                mailbox_email,
                format_backfill_error(exc),
            )
            await session.commit()


async def run_backfill_locked(
    session: AsyncSession,
    user_id: str,
    mailbox_email: str,
) -> None:
    try:
        connection_row = await get_connection(session, user_id, mailbox_email)
        if connection_row is None:
            logger.warning('backfill skipped unknown connection user=%s mailbox=%s', user_id, mailbox_email)
            return

        connection = connection_row.connection
        if connection.backfill_completed_at is not None:
            logger.info(
                'backfill skipped already completed user=%s mailbox=%s',
                user_id,
                mailbox_email,
            )
            return
        if connection.status != 'active':
            return

        tokens = connection_row.tokens
        provider = get_mail_provider(connection.provider)
        on_token_update = make_token_update_callback(session, connection)

        max_messages = connection.backfill_max_messages
        if max_messages is None:
            max_messages = BACKFILL_MAX_MESSAGES

        connection.backfill_imported_count = 0
        connection.backfill_target_count = max_messages
        await session.flush()
        await session.commit()

        async for message in provider.backfill_mailbox(
            mailbox_email=mailbox_email,
            refresh_token=tokens.refresh_token,
            access_token=tokens.access_token,
            access_token_expires_at=tokens.access_token_expires_at,
            on_token_update=on_token_update,
            max_messages=max_messages,
        ):
            await apply_ingested_message(
                session,
                user_id=user_id,
                mailbox_email=mailbox_email,
                provider=connection.provider,
                message=message,
                source='backfill',
            )
            connection.backfill_imported_count += 1
            await session.flush()
            await session.commit()

        await set_backfill_completed(session, connection, error=None)
        await session.commit()
    except Exception as e:
        logger.exception('backfill failed user=%s mailbox=%s', user_id, mailbox_email)
        await session.rollback()
        connection_row = await get_connection(session, user_id, mailbox_email)
        if connection_row is not None:
            await set_backfill_completed(
                session,
                connection_row.connection,
                error=format_backfill_error(e),
            )
            await session.commit()
