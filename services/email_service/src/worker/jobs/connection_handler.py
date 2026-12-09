import asyncio
import logging

from db.session import async_session_factory
from repositories.connections_repo import record_backfill_failure_message, set_backfill_max_messages
from worker.jobs.backfill import run_backfill_for_mailbox
from worker.jobs.catch_up import run_catch_up_for_mailbox
from worker.jobs.live_sync import register_live_sync_for_mailbox
from worker.jobs.sync_connection_tokens import mirror_connection_from_broker
from worker.jobs.teardown import teardown_mailbox

logger = logging.getLogger(__name__)


async def handle_connection_changed(payload: dict) -> None:
    user_id = payload.get('user_id')
    raw_mailbox = payload.get('mailbox_email') or payload.get('account_key')
    mailbox_email = (raw_mailbox or '').strip().lower() or None
    provider = payload.get('provider', 'google')
    event = payload.get('event', 'linked')
    capabilities = payload.get('capabilities') or ['mail']
    if not user_id or not mailbox_email:
        logger.warning('connection.changed missing fields payload=%s', payload)
        return

    logger.info(
        'connection.changed user=%s mailbox=%s event=%s capabilities=%s',
        user_id,
        mailbox_email,
        event,
        capabilities,
    )
    if event == 'unlinked':
        if 'mail' in capabilities or not payload.get('event_version'):
            await teardown_mailbox(user_id, mailbox_email)
        return

    if 'mail' not in capabilities:
        logger.info('skip mail pipeline — no mail capability user=%s', user_id)
        return

    mirrored = await mirror_connection_from_broker(user_id, mailbox_email, provider)
    if not mirrored:
        logger.error(
            'mail pipeline aborted — connection tokens not mirrored user=%s mailbox=%s',
            user_id,
            mailbox_email,
        )
        async with async_session_factory() as session:
            await record_backfill_failure_message(
                session,
                user_id,
                mailbox_email,
                'Could not load OAuth tokens from the connection service. '
                'Check that email-sync and connection-service share INTERNAL_SERVICE_SECRET.',
            )
            await session.commit()
        return
    raw_max = payload.get('backfill_max_messages')
    backfill_max = int(raw_max) if raw_max is not None else None
    should_run_backfill = True
    if backfill_max is not None:
        async with async_session_factory() as session:
            should_run_backfill = await set_backfill_max_messages(
                session,
                user_id,
                mailbox_email,
                backfill_max,
            )
            await session.commit()
    asyncio.create_task(
        _run_mail_link_pipeline(
            user_id=user_id,
            mailbox_email=mailbox_email,
            should_run_backfill=should_run_backfill,
        ),
        name=f'mail-link-{mailbox_email}',
    )


async def _run_mail_link_pipeline(
    *,
    user_id: str,
    mailbox_email: str,
    should_run_backfill: bool,
) -> None:
    if should_run_backfill:
        await run_backfill_for_mailbox(user_id, mailbox_email)
    else:
        logger.info(
            'backfill already in progress, skipping duplicate linked event user=%s mailbox=%s',
            user_id,
            mailbox_email,
        )
    try:
        await register_live_sync_for_mailbox(user_id, mailbox_email)
    except Exception:
        logger.exception(
            'live sync registration failed user=%s mailbox=%s',
            user_id,
            mailbox_email,
        )
    try:
        await run_catch_up_for_mailbox(user_id, mailbox_email)
    except Exception:
        logger.exception(
            'catch-up failed user=%s mailbox=%s',
            user_id,
            mailbox_email,
        )
