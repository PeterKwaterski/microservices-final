import asyncio
import hashlib
import time
from contextlib import asynccontextmanager
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import EmailConnection
from db.session import engine
from repositories.connections_repo import update_connection_tokens

DEFAULT_MAILBOX_LOCK_TIMEOUT_SECONDS = 120.0
_MAILBOX_LOCK_POLL_SECONDS = 0.5


class MailboxLockTimeout(TimeoutError):
    """Raised when pg_try_advisory_lock cannot be acquired within the timeout."""


def mailbox_lock_key(user_id: str, mailbox_email: str) -> int:
    digest = hashlib.sha256(f'{user_id}:{mailbox_email}'.encode()).digest()
    return int.from_bytes(digest[:8], 'big', signed=False) & ((1 << 63) - 1)


@asynccontextmanager
async def mailbox_advisory_lock(
    session: AsyncSession,
    user_id: str,
    mailbox_email: str,
    *,
    timeout_seconds: float = DEFAULT_MAILBOX_LOCK_TIMEOUT_SECONDS,
):
    """Serialise work on one mailbox across workers.

    The lock is a session-level Postgres advisory lock, so it belongs to one database
    connection. It is taken on a dedicated connection held for the whole block: callers
    commit `session` inside the block, which can hand the session a different pooled
    connection, and unlocking through it would leave the lock stuck on the original one.
    `session` is accepted for call-site compatibility but not used for locking.
    """
    del session
    key = mailbox_lock_key(user_id, mailbox_email)
    deadline = time.monotonic() + timeout_seconds
    async with engine.connect() as lock_conn:
        while True:
            result = await lock_conn.execute(text('SELECT pg_try_advisory_lock(:key)'), {'key': key})
            await lock_conn.commit()
            if result.scalar():
                break
            if time.monotonic() >= deadline:
                raise MailboxLockTimeout(
                    f'timed out after {timeout_seconds:.0f}s waiting for mailbox lock '
                    f'(user={user_id} mailbox={mailbox_email})'
                )
            await asyncio.sleep(_MAILBOX_LOCK_POLL_SECONDS)
        try:
            yield
        finally:
            await lock_conn.execute(text('SELECT pg_advisory_unlock(:key)'), {'key': key})
            await lock_conn.commit()


def make_token_update_callback(session: AsyncSession, connection: EmailConnection):
    async def on_token_update(
        *,
        access_token: str,
        access_token_expires_at: datetime | None,
        refresh_token: str | None = None,
    ) -> None:
        await update_connection_tokens(
            session,
            connection,
            access_token=access_token,
            access_token_expires_at=access_token_expires_at,
            refresh_token=refresh_token,
        )

    return on_token_update
