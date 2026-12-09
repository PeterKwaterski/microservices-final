import logging

from sqlalchemy.ext.asyncio import AsyncSession

from providers.base import MailProvider
from providers.types import TRASH_FOLDER, MailboxCatchUpResult, WebhookProcessResult
from repositories.connections_repo import ConnectionRow
from services.ingest_pipeline import apply_deleted_message, apply_ingested_message
from services.ingest_types import IngestSource

logger = logging.getLogger(__name__)


async def apply_sync_message_ids(
    session: AsyncSession,
    *,
    connection_row: ConnectionRow,
    provider_impl: MailProvider,
    message_ids: list[str],
    deleted_message_ids: list[str],
    source: IngestSource,
    on_token_update,
) -> None:
    connection = connection_row.connection
    tokens = connection_row.tokens
    mailbox_email = connection.mailbox_email

    for provider_message_id in deleted_message_ids:
        await apply_deleted_message(
            session,
            user_id=connection.user_id,
            mailbox_email=mailbox_email,
            provider=connection.provider,
            provider_message_id=provider_message_id,
            source=source,
        )

    for message_id in message_ids:
        try:
            ingested = await provider_impl.fetch_message_as_ingested(
                mailbox_email=mailbox_email,
                refresh_token=tokens.refresh_token,
                access_token=tokens.access_token,
                access_token_expires_at=tokens.access_token_expires_at,
                on_token_update=on_token_update,
                message_id=message_id,
            )
        except Exception:
            logger.exception(
                'fetch message failed user=%s mailbox=%s message_id=%s',
                connection.user_id,
                mailbox_email,
                message_id,
            )
            continue
        if ingested.folder == TRASH_FOLDER:
            await apply_deleted_message(
                session,
                user_id=connection.user_id,
                mailbox_email=mailbox_email,
                provider=connection.provider,
                provider_message_id=ingested.provider_message_id,
                source=source,
            )
            continue
        await apply_ingested_message(
            session,
            user_id=connection.user_id,
            mailbox_email=mailbox_email,
            provider=connection.provider,
            message=ingested,
            source=source,
        )


async def apply_webhook_process_result(
    session: AsyncSession,
    *,
    connection_row: ConnectionRow,
    provider_impl: MailProvider,
    result: WebhookProcessResult,
    on_token_update,
) -> None:
    await apply_sync_message_ids(
        session,
        connection_row=connection_row,
        provider_impl=provider_impl,
        message_ids=result.message_ids,
        deleted_message_ids=result.deleted_message_ids,
        source='webhook',
        on_token_update=on_token_update,
    )


async def apply_catch_up_result(
    session: AsyncSession,
    *,
    connection_row: ConnectionRow,
    provider_impl: MailProvider,
    result: MailboxCatchUpResult,
    on_token_update,
    source: IngestSource = 'sync',
) -> None:
    await apply_sync_message_ids(
        session,
        connection_row=connection_row,
        provider_impl=provider_impl,
        message_ids=result.message_ids,
        deleted_message_ids=result.deleted_message_ids,
        source=source,
        on_token_update=on_token_update,
    )
