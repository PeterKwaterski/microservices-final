import logging

from worker.jobs.backfill import run_backfill_for_mailbox
from worker.jobs.catch_up import run_catch_up_for_mailbox
from worker.jobs.live_sync import register_live_sync_for_mailbox
from worker.jobs.sync_connection_tokens import mirror_connection_from_broker
from worker.jobs.teardown import teardown_mailbox

logger = logging.getLogger(__name__)


async def handle_connection_changed(payload: dict) -> None:
    user_id = payload.get('user_id')
    mailbox_email = payload.get('mailbox_email') or payload.get('account_key')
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

    await mirror_connection_from_broker(user_id, mailbox_email, provider)
    await run_backfill_for_mailbox(user_id, mailbox_email)
    await register_live_sync_for_mailbox(user_id, mailbox_email)
    await run_catch_up_for_mailbox(user_id, mailbox_email)