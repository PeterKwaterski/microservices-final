import hashlib
from contextlib import asynccontextmanager
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import EmailConnection
from repositories.connections_repo import update_connection_tokens


def mailbox_lock_key(user_id: str, mailbox_email: str) -> int:
    digest = hashlib.sha256(f'{user_id}:{mailbox_email}'.encode()).digest()
    return int.from_bytes(digest[:8], 'big', signed=False) & ((1 << 63) - 1)


@asynccontextmanager
async def mailbox_advisory_lock(session: AsyncSession, user_id: str, mailbox_email: str):
    key = mailbox_lock_key(user_id, mailbox_email)
    await session.execute(text('SELECT pg_advisory_lock(:key)'), {'key': key})
    try:
        yield
    finally:
        await session.execute(text('SELECT pg_advisory_unlock(:key)'), {'key': key})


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