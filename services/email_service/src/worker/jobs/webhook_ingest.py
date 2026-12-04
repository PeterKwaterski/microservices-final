import base64
import json
import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from db.session import async_session_factory
from providers.google.provider import GoogleMailProvider
from providers.registry import get_mail_provider
from repositories.connections_repo import get_connection
from repositories.sync_state_repo import get_sync_state_by_graph_subscription
from worker.jobs.common import mailbox_advisory_lock, make_token_update_callback
from worker.jobs.sync_apply import apply_webhook_process_result

logger = logging.getLogger(__name__)


@asynccontextmanager
async def optional_mailbox_lock(session, user_id: str, mailbox_email: str):
    async with mailbox_advisory_lock(session, user_id, mailbox_email):
        yield


async def ingest_graph_notification(subscription_id: str, payload: dict) -> None:
    async with async_session_factory() as session:
        sync_state = await get_sync_state_by_graph_subscription(session, subscription_id)
        if sync_state is None:
            logger.warning('unknown graph subscription_id=%s', subscription_id)
            return

        async with optional_mailbox_lock(
            session, sync_state.user_id, sync_state.mailbox_email
        ):
            connection_row = await get_connection(
                session, sync_state.user_id, sync_state.mailbox_email
            )
            if connection_row is None:
                return

            connection = connection_row.connection
            if connection.status != 'active':
                return

            provider = get_mail_provider(connection.provider)
            on_token_update = make_token_update_callback(session, connection)

            if sync_state.graph_client_state:
                for item in payload.get('value', []) or []:
                    client_state = item.get('clientState')
                    if client_state and client_state != sync_state.graph_client_state:
                        logger.warning('graph clientState mismatch subscription=%s', subscription_id)
                        return

            result = await provider.process_webhook(payload)
            await apply_webhook_process_result(
                session,
                connection_row=connection_row,
                provider_impl=provider,
                result=result,
                on_token_update=on_token_update,
            )

            sync_state.last_webhook_at = datetime.now(UTC)
            await session.commit()


def decode_pubsub_data(payload: dict) -> dict | None:
    message = payload.get('message', {})
    data_b64 = message.get('data')
    if not data_b64:
        return None
    padded = data_b64 + '=' * (-len(data_b64) % 4)
    return json.loads(base64.b64decode(padded).decode('utf-8'))


async def ingest_google_pubsub(payload: dict) -> None:
    decoded = decode_pubsub_data(payload)
    if not decoded:
        return

    mailbox_email = (decoded.get('emailAddress') or '').strip().lower()
    history_id = decoded.get('historyId')
    if not mailbox_email or not history_id:
        return

    async with async_session_factory() as session:
        from sqlalchemy import select

        from db.models import MailboxSyncState

        stmt = select(MailboxSyncState).where(
            MailboxSyncState.mailbox_email == mailbox_email,
        )
        sync_state = (await session.execute(stmt)).scalar_one_or_none()
        if sync_state is None:
            logger.warning('google pubsub unknown mailbox=%s', mailbox_email)
            return

        async with optional_mailbox_lock(
            session, sync_state.user_id, sync_state.mailbox_email
        ):
            connection_row = await get_connection(
                session, sync_state.user_id, sync_state.mailbox_email
            )
            if connection_row is None:
                return

            connection = connection_row.connection
            if connection.provider != 'google' or connection.status != 'active':
                return

            provider = GoogleMailProvider()
            on_token_update = make_token_update_callback(session, connection)
            start_id = sync_state.gmail_history_id or str(history_id)
            webhook_result, new_history_id = await provider.sync_gmail_history(
                mailbox_email=sync_state.mailbox_email,
                refresh_token=connection_row.tokens.refresh_token,
                access_token=connection_row.tokens.access_token,
                access_token_expires_at=connection_row.tokens.access_token_expires_at,
                on_token_update=on_token_update,
                start_history_id=str(start_id),
            )
            await apply_webhook_process_result(
                session,
                connection_row=connection_row,
                provider_impl=provider,
                result=webhook_result,
                on_token_update=on_token_update,
            )
            if new_history_id:
                sync_state.gmail_history_id = new_history_id
            sync_state.last_webhook_at = datetime.now(UTC)
            await session.commit()