from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from db.models import EmailConnection
from repositories.connections_repo import update_connection_tokens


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