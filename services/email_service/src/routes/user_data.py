"""Delete everything this service stores for one user (Admin -> "Reset my data").

Only the API gateway can call this: the request must carry the gateway's user-action token.
Services hold just its SHA-256 hash, so the agent (which never has the token) cannot reset data.
Rows in every table with a user_id column are removed; provider data (Gmail, Outlook, GitHub)
is never touched.
"""

import hashlib
import hmac
import logging
import os

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter()

SERVICE_NAME = 'email-api'
_TOKEN_SHA256 = os.getenv('USER_ACTION_SECRET_SHA256', '').strip().lower()
_TOKEN_PLAIN = os.getenv('USER_ACTION_SECRET', '')


def _token_ok(token: str | None) -> bool:
    if not token:
        return False
    if _TOKEN_PLAIN and hmac.compare_digest(token, _TOKEN_PLAIN):
        return True
    digest = hashlib.sha256(token.encode()).hexdigest()
    return bool(_TOKEN_SHA256) and hmac.compare_digest(digest, _TOKEN_SHA256)


async def purge_user_rows(session: AsyncSession, user_id: str) -> dict[str, int]:
    tables = (
        await session.execute(
            text(
                "SELECT table_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND column_name = 'user_id'"
            )
        )
    ).scalars().all()
    deleted: dict[str, int] = {}
    pending = list(tables)
    # Child tables may reference parents; retry until every table is cleared.
    for _ in range(len(pending) + 1):
        failed: list[str] = []
        for table in pending:
            try:
                async with session.begin_nested():
                    result = await session.execute(
                        text(f'DELETE FROM "{table}" WHERE user_id = :uid'), {'uid': user_id}
                    )
                deleted[table] = deleted.get(table, 0) + (result.rowcount or 0)
            except DBAPIError:
                failed.append(table)
        if not failed:
            break
        pending = failed
    else:
        logger.warning('%s: could not clear tables %s for user %s', SERVICE_NAME, pending, user_id)
    await session.commit()
    return deleted


async def _stop_live_sync(session: AsyncSession, user_id: str) -> None:
    """Stop Gmail/Outlook push for each mailbox first, so nothing syncs back in."""
    from worker.jobs.teardown import teardown_mailbox

    mailboxes = (
        await session.execute(
            text('SELECT mailbox_email FROM email_connections WHERE user_id = :uid'), {'uid': user_id}
        )
    ).scalars().all()
    for mailbox in mailboxes:
        try:
            await teardown_mailbox(user_id, mailbox)
        except Exception:
            logger.exception('reset: teardown failed user=%s mailbox=%s', user_id, mailbox)


@router.delete('/internal/user-data')
async def delete_user_data(
    x_user_id: str = Header(..., alias='X-User-Id'),
    x_user_action_token: str | None = Header(None, alias='X-User-Action-Token'),
    session: AsyncSession = Depends(get_db),
):
    if not _token_ok(x_user_action_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Reset requires a request from the user')
    await _stop_live_sync(session, x_user_id)
    deleted = await purge_user_rows(session, x_user_id)
    logger.info('%s: reset user data user=%s rows=%s', SERVICE_NAME, x_user_id, sum(deleted.values()))
    return {'service': SERVICE_NAME, 'deleted': {k: v for k, v in deleted.items() if v}}
