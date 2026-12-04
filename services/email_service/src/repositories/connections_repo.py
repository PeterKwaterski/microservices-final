from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from credentials.cipher import SecretsCipher, get_secrets_cipher
from db.models import EmailConnection


@dataclass(frozen=True)
class ConnectionTokens:
    refresh_token: str
    access_token: str | None
    access_token_expires_at: datetime | None


@dataclass(frozen=True)
class ConnectionRow:
    connection: EmailConnection
    tokens: ConnectionTokens


def to_tokens(connection: EmailConnection, cipher: SecretsCipher) -> ConnectionTokens:
    return ConnectionTokens(
        refresh_token=cipher.decrypt(connection.encrypted_refresh_token),
        access_token=(
            cipher.decrypt(connection.encrypted_access_token)
            if connection.encrypted_access_token
            else None
        ),
        access_token_expires_at=connection.access_token_expires_at,
    )


def to_connection_row(connection: EmailConnection, cipher: SecretsCipher | None = None) -> ConnectionRow:
    cipher = cipher or get_secrets_cipher()
    return ConnectionRow(connection=connection, tokens=to_tokens(connection, cipher))


async def upsert_connection(
    session: AsyncSession,
    user_id: str,
    provider: str,
    mailbox_email: str,
    refresh_token: str,
    *,
    access_token: str | None = None,
    access_token_expires_at: datetime | None = None,
    provider_account_id: str | None = None,
    cipher: SecretsCipher | None = None,
) -> EmailConnection:
    cipher = cipher or get_secrets_cipher()
    stmt = select(EmailConnection).where(
        EmailConnection.user_id == user_id,
        EmailConnection.mailbox_email == mailbox_email,
    )
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing is not None:
        row = existing
        row.provider = provider
        row.status = 'active'
        if row.backfill_error:
            row.backfill_error = None
    else:
        row = EmailConnection(
            user_id=user_id,
            mailbox_email=mailbox_email,
            provider=provider,
            status='active',
            encrypted_refresh_token='',
        )
        session.add(row)

    row.encrypted_refresh_token = cipher.encrypt(refresh_token)
    row.encrypted_access_token = cipher.encrypt(access_token) if access_token else None
    row.access_token_expires_at = access_token_expires_at
    row.provider_account_id = provider_account_id
    await session.flush()
    return row


async def list_connections(
    session: AsyncSession,
    user_id: str,
) -> list[EmailConnection]:
    stmt = (
        select(EmailConnection)
        .where(EmailConnection.user_id == user_id)
        .order_by(EmailConnection.mailbox_email.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_connection(
    session: AsyncSession,
    user_id: str,
    mailbox_email: str,
) -> ConnectionRow | None:
    stmt = select(EmailConnection).where(
        EmailConnection.user_id == user_id,
        EmailConnection.mailbox_email == mailbox_email,
    )
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    if row is None:
        return None
    return to_connection_row(row)


async def get_connections_for_user(
    session: AsyncSession,
    user_id: str,
) -> list[ConnectionRow]:
    rows = await list_connections(session, user_id)
    return [to_connection_row(row) for row in rows]


async def update_connection_tokens(
    session: AsyncSession,
    connection: EmailConnection,
    *,
    access_token: str | None,
    access_token_expires_at: datetime | None,
    refresh_token: str | None = None,
    cipher: SecretsCipher | None = None,
) -> None:
    cipher = cipher or get_secrets_cipher()
    if refresh_token is not None:
        connection.encrypted_refresh_token = cipher.encrypt(refresh_token)
    if access_token is not None:
        connection.encrypted_access_token = cipher.encrypt(access_token)
    connection.access_token_expires_at = access_token_expires_at
    await session.flush()


async def revoke_connection(
    session: AsyncSession,
    user_id: str,
    mailbox_email: str,
) -> EmailConnection | None:
    stmt = select(EmailConnection).where(
        EmailConnection.user_id == user_id,
        EmailConnection.mailbox_email == mailbox_email,
    )
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    if row is None:
        return None
    row.status = 'revoked'
    await session.flush()
    return row


async def set_backfill_completed(
    session: AsyncSession,
    connection: EmailConnection,
    *,
    error: str | None = None,
) -> None:
    if error:
        connection.backfill_error = error
    else:
        connection.backfill_completed_at = datetime.now(UTC)
        connection.backfill_error = None
    await session.flush()