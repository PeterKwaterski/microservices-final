import logging

from db.session import async_session_factory
from providers.registry import get_mail_provider
from repositories.connections_repo import get_connection, revoke_connection
from repositories.sync_state_repo import clear_live_sync_fields, get_sync_state
from worker.jobs.common import mailbox_advisory_lock, make_token_update_callback

logger = logging.getLogger(__name__)


async def teardown_mailbox(user_id: str, mailbox_email: str) -> None:
    async with async_session_factory() as session:
        async with mailbox_advisory_lock(session, user_id, mailbox_email):
            connection_row = await get_connection(session, user_id, mailbox_email)
            if connection_row is None:
                return

            connection = connection_row.connection
            tokens = connection_row.tokens
            sync_state = await get_sync_state(session, user_id, mailbox_email)
            provider_impl = get_mail_provider(connection.provider)
            on_token_update = make_token_update_callback(session, connection)

            subscription_id = sync_state.graph_subscription_id if sync_state else None
            try:
                await provider_impl.teardown_live_sync(
                    refresh_token=tokens.refresh_token,
                    access_token=tokens.access_token,
                    access_token_expires_at=tokens.access_token_expires_at,
                    on_token_update=on_token_update,
                    graph_subscription_id=subscription_id,
                )
            except Exception:
                logger.exception('teardown failed user=%s mailbox=%s', user_id, mailbox_email)

            if sync_state is not None:
                await clear_live_sync_fields(session, sync_state)

            await revoke_connection(session, user_id, mailbox_email)
            await session.commit()
            logger.info('mailbox teardown completed user=%s mailbox=%s', user_id, mailbox_email)
