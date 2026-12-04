import logging

from worker.jobs.backfill import run_backfill_for_mailbox
from worker.jobs.live_sync import register_live_sync_for_mailbox

logger = logging.getLogger(__name__)


async def handle_connection_changed(payload: dict) -> None:
    user_id = payload.get('user_id')
    mailbox_email = payload.get('mailbox_email')
    if not user_id or not mailbox_email:
        logger.warning('connection.changed missing fields payload=%s', payload)
        return

    logger.info('connection.changed user=%s mailbox=%s', user_id, mailbox_email)
    await run_backfill_for_mailbox(user_id, mailbox_email)
    await register_live_sync_for_mailbox(user_id, mailbox_email)