import logging

from sqlalchemy import select

from db.models import EmailConnection
from db.session import async_session_factory
from worker.jobs.catch_up import run_catch_up_for_mailbox

logger = logging.getLogger(__name__)


async def run_delta_sync_sweep() -> None:
    async with async_session_factory() as session:
        stmt = select(EmailConnection).where(EmailConnection.status == 'active')
        connections = list((await session.execute(stmt)).scalars().all())

    for connection in connections:
        try:
            await run_catch_up_for_mailbox(connection.user_id, connection.mailbox_email)
        except Exception:
            logger.exception(
                'delta sync failed user=%s mailbox=%s',
                connection.user_id,
                connection.mailbox_email,
            )
