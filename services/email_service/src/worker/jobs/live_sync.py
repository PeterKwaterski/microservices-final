import logging
import secrets
from datetime import UTC, datetime

from config import WEBHOOK_PUBLIC_BASE_URL
from db.session import async_session_factory
from providers.registry import get_mail_provider
from repositories.connections_repo import get_connection
from repositories.sync_state_repo import upsert_sync_state
from worker.jobs.common import make_token_update_callback

logger = logging.getLogger(__name__)


def graph_webhook_url() -> str:
    base = WEBHOOK_PUBLIC_BASE_URL.rstrip('/')
    return f'{base}/webhooks/microsoft/graph'


async def register_live_sync_for_mailbox(user_id: str, mailbox_email: str) -> None:
    async with async_session_factory() as session:
        connection_row = await get_connection(session, user_id, mailbox_email)
        if connection_row is None:
            return

        connection = connection_row.connection
        tokens = connection_row.tokens
        provider = get_mail_provider(connection.provider)
        on_token_update = make_token_update_callback(session, connection)

        sync_state = await upsert_sync_state(
            session,
            user_id=user_id,
            mailbox_email=mailbox_email,
            provider=connection.provider,
        )
        client_state = sync_state.graph_client_state or secrets.token_urlsafe(24)

        existing_sub = sync_state.graph_subscription_id
        if connection.provider == 'microsoft' and existing_sub:
            registration = await provider.renew_live_sync(
                mailbox_email=mailbox_email,
                refresh_token=tokens.refresh_token,
                access_token=tokens.access_token,
                access_token_expires_at=tokens.access_token_expires_at,
                on_token_update=on_token_update,
                webhook_notification_url=graph_webhook_url(),
                client_state=client_state,
                graph_subscription_id=existing_sub,
            )
        else:
            registration = await provider.register_live_sync(
                mailbox_email=mailbox_email,
                refresh_token=tokens.refresh_token,
                access_token=tokens.access_token,
                access_token_expires_at=tokens.access_token_expires_at,
                on_token_update=on_token_update,
                webhook_notification_url=graph_webhook_url(),
                client_state=client_state,
            )

        sync_state.gmail_history_id = registration.gmail_history_id
        sync_state.watch_expiration = registration.watch_expiration
        sync_state.graph_subscription_id = registration.graph_subscription_id
        sync_state.graph_client_state = registration.graph_client_state or client_state
        sync_state.subscription_expires_at = registration.subscription_expires_at
        sync_state.last_error = None
        await session.commit()
        logger.info('live sync registered user=%s mailbox=%s', user_id, mailbox_email)


async def renew_expiring_subscriptions() -> None:
    from datetime import timedelta

    from repositories.sync_state_repo import list_expiring_subscriptions

    async with async_session_factory() as session:
        rows = await list_expiring_subscriptions(session, within=timedelta(hours=24))
        for sync_state in rows:
            try:
                await register_live_sync_for_mailbox(sync_state.user_id, sync_state.mailbox_email)
            except Exception:
                logger.exception(
                    'subscription renew failed user=%s mailbox=%s',
                    sync_state.user_id,
                    sync_state.mailbox_email,
                )
                sync_state.last_error = 'renew_failed'
                sync_state.last_webhook_at = datetime.now(UTC)
                await session.commit()