import json
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from credentials.cipher import get_secrets_cipher
from db.models import McpCatalog, UserMcpConnection


async def list_catalog(session: AsyncSession) -> list[McpCatalog]:
    result = await session.execute(select(McpCatalog).order_by(McpCatalog.id))
    return list(result.scalars().all())


async def get_catalog_item(session: AsyncSession, catalog_id: str) -> McpCatalog | None:
    result = await session.execute(
        select(McpCatalog).where(McpCatalog.id == catalog_id)
    )
    return result.scalar_one_or_none()


async def list_user_connections(
    session: AsyncSession, user_id: str
) -> list[UserMcpConnection]:
    stmt = (
        select(UserMcpConnection)
        .where(UserMcpConnection.user_id == user_id)
        .order_by(UserMcpConnection.created_at)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_connection(
    session: AsyncSession, user_id: str, connection_id: uuid.UUID
) -> UserMcpConnection | None:
    stmt = select(UserMcpConnection).where(
        UserMcpConnection.user_id == user_id,
        UserMcpConnection.id == connection_id,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def insert_connection(
    session: AsyncSession, row: UserMcpConnection
) -> UserMcpConnection:
    session.add(row)
    await session.flush()
    return row


async def delete_connection(
    session: AsyncSession, user_id: str, connection_id: uuid.UUID
) -> bool:
    row = await get_connection(session, user_id, connection_id)
    if row is None:
        return False
    await session.delete(row)
    await session.flush()
    return True


def encrypt_config(config: dict[str, Any]) -> str:
    cipher = get_secrets_cipher()
    return cipher.encrypt(json.dumps(config))


def decrypt_config(encrypted: str | None) -> dict[str, Any]:
    if not encrypted:
        return {}
    cipher = get_secrets_cipher()
    return json.loads(cipher.decrypt(encrypted))
