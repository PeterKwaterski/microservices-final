import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from credentials.cipher import SecretsCipher, get_secrets_cipher
from db.models import ConnectionCapability, ProviderConnection


CAPABILITIES_BY_PROVIDER: dict[str, list[str]] = {
    'google': ['mail'],
    'microsoft': ['mail', 'teams_chat'],
    'github': ['github_api'],
}


@dataclass(frozen=True)
class ConnectionTokens:
    refresh_token: str
    access_token: str | None
    access_token_expires_at: datetime | None


async def upsert_connection(
    session: AsyncSession,
    *,
    user_id: str,
    provider: str,
    account_key: str,
    refresh_token: str,
    access_token: str | None,
    access_token_expires_at: datetime | None,
    provider_account_id: str | None,
    cipher: SecretsCipher | None = None,
) -> ProviderConnection:
    cipher = cipher or get_secrets_cipher()
    stmt = select(ProviderConnection).where(
        ProviderConnection.user_id == user_id,
        ProviderConnection.provider == provider,
        ProviderConnection.account_key == account_key,
    )
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    if row is None:
        row = ProviderConnection(
            user_id=user_id,
            provider=provider,
            account_key=account_key,
            encrypted_refresh_token='',
        )
        session.add(row)
    row.status = 'active'
    row.encrypted_refresh_token = cipher.encrypt(refresh_token)
    row.encrypted_access_token = cipher.encrypt(access_token) if access_token else None
    row.access_token_expires_at = access_token_expires_at
    row.provider_account_id = provider_account_id
    await session.flush()
    caps = CAPABILITIES_BY_PROVIDER.get(provider, [])
    for cap in caps:
        existing = await session.get(
            ConnectionCapability, {'connection_id': row.id, 'capability': cap}
        )
        if existing is None:
            session.add(
                ConnectionCapability(connection_id=row.id, capability=cap, enabled=True)
            )
    await session.flush()
    return row


async def list_connections(session: AsyncSession, user_id: str) -> list[ProviderConnection]:
    stmt = (
        select(ProviderConnection)
        .where(ProviderConnection.user_id == user_id)
        .order_by(ProviderConnection.account_key)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_capabilities(session: AsyncSession, connection_id: uuid.UUID) -> list[str]:
    stmt = select(ConnectionCapability).where(
        ConnectionCapability.connection_id == connection_id,
        ConnectionCapability.enabled.is_(True),
    )
    result = await session.execute(stmt)
    return [row.capability for row in result.scalars().all()]


async def get_connection_by_account(
    session: AsyncSession, user_id: str, account_key: str
) -> ProviderConnection | None:
    stmt = select(ProviderConnection).where(
        ProviderConnection.user_id == user_id,
        ProviderConnection.account_key == account_key,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_connection_by_id(
    session: AsyncSession, connection_id: uuid.UUID, user_id: str | None = None
) -> ProviderConnection | None:
    stmt = select(ProviderConnection).where(ProviderConnection.id == connection_id)
    if user_id:
        stmt = stmt.where(ProviderConnection.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def revoke_connection(
    session: AsyncSession, user_id: str, account_key: str
) -> ProviderConnection | None:
    row = await get_connection_by_account(session, user_id, account_key)
    if row is None:
        return None
    row.status = 'revoked'
    await session.flush()
    return row


def decrypt_tokens(row: ProviderConnection, cipher: SecretsCipher | None = None) -> ConnectionTokens:
    cipher = cipher or get_secrets_cipher()
    return ConnectionTokens(
        refresh_token=cipher.decrypt(row.encrypted_refresh_token),
        access_token=(
            cipher.decrypt(row.encrypted_access_token) if row.encrypted_access_token else None
        ),
        access_token_expires_at=row.access_token_expires_at,
    )


async def update_tokens(
    session: AsyncSession,
    row: ProviderConnection,
    *,
    access_token: str | None,
    access_token_expires_at: datetime | None,
    refresh_token: str | None = None,
    cipher: SecretsCipher | None = None,
) -> None:
    cipher = cipher or get_secrets_cipher()
    if refresh_token:
        row.encrypted_refresh_token = cipher.encrypt(refresh_token)
    if access_token:
        row.encrypted_access_token = cipher.encrypt(access_token)
    row.access_token_expires_at = access_token_expires_at
    await session.flush()