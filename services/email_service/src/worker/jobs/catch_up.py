import logging

from db.session import async_session_factory
from providers.registry import get_mail_provider
from repositories.connections_repo import get_connection
from repositories.sync_state_repo import get_sync_state
from worker.jobs.common import mailbox_advisory_lock, make_token_update_callback
from worker.jobs.sync_apply import apply_catch_up_result

logger = logging.getLogger(__name__)


async def run_catch_up_for_mailbox(user_id: str, mailbox_email: str) -> None:
    async with async_session_factory() as session:
        async with mailbox_advisory_lock(session, user_id, mailbox_email):
            connection_row = await get_connection(session, user_id, mailbox_email)
            if connection_row is None:
                logger.warning('catch-up skipped unknown connection user=%s mailbox=%s', user_id, mailbox_email)
                return
            if connection_row.connection.status != 'active':
                return

            sync_state = await get_sync_state(session, user_id, mailbox_email)
            connection = connection_row.connection
            tokens = connection_row.tokens
            provider_impl = get_mail_provider(connection.provider)
            on_token_update = make_token_update_callback(session, connection)

            gmail_history_id = sync_state.gmail_history_id if sync_state else None
            graph_delta_link = sync_state.graph_delta_link if sync_state else None
            if connection.provider == 'google' and not gmail_history_id:
                logger.info('catch-up skipped no gmail cursor user=%s mailbox=%s', user_id, mailbox_email)
                return

            result = await provider_impl.catch_up_mailbox(
                mailbox_email=mailbox_email,
                refresh_token=tokens.refresh_token,
                access_token=tokens.access_token,
                access_token_expires_at=tokens.access_token_expires_at,
                on_token_update=on_token_update,
                gmail_history_id=gmail_history_id,
                graph_delta_link=graph_delta_link,
            )
            await apply_catch_up_result(
                session,
                connection_row=connection_row,
                provider_impl=provider_impl,
                result=result,
                on_token_update=on_token_update,
                source='sync',
            )
            if sync_state is not None:
                if result.gmail_history_id:
                    sync_state.gmail_history_id = result.gmail_history_id
                if result.graph_delta_link:
                    sync_state.graph_delta_link = result.graph_delta_link
            await session.commit()
            logger.info(
                'catch-up completed user=%s mailbox=%s upserts=%s deletes=%s',
                user_id,
                mailbox_email,
                len(result.message_ids),
                len(result.deleted_message_ids),
            )
