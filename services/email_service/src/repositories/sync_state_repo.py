from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import MailboxSyncState

async def get_sync_state(
    session: AsyncSession,
    user_id: str,
    mailbox_email: str,
) -> MailboxSyncState | None:
    stmt = select(MailboxSyncState).where(
        MailboxSyncState.user_id == user_id,
        MailboxSyncState.mailbox_email == mailbox_email,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_sync_state_by_graph_subscription(
    session: AsyncSession,
    subscription_id: str,
) -> MailboxSyncState | None:
    stmt = select(MailboxSyncState).where(
        MailboxSyncState.graph_subscription_id == subscription_id,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def upsert_sync_state(
    session: AsyncSession,
    *,
    user_id: str,
    mailbox_email: str,
    provider: str,
) -> MailboxSyncState:
    row = await get_sync_state(session, user_id, mailbox_email)
    if row is None:
        row = MailboxSyncState(
            user_id=user_id,
            mailbox_email=mailbox_email,
            provider=provider,
        )
        session.add(row)
        await session.flush()
    return row


async def list_active_sync_states(session: AsyncSession) -> list[MailboxSyncState]:
    stmt = select(MailboxSyncState)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def clear_live_sync_fields(session: AsyncSession, sync_state: MailboxSyncState) -> None:
    sync_state.gmail_history_id = None
    sync_state.watch_expiration = None
    sync_state.graph_subscription_id = None
    sync_state.graph_delta_link = None
    sync_state.graph_client_state = None
    sync_state.subscription_expires_at = None
    sync_state.last_error = None
    await session.flush()


async def list_expiring_subscriptions(
    session: AsyncSession,
    *,
    within: timedelta,
) -> list[MailboxSyncState]:
    threshold = datetime.now(UTC) + within
    stmt = select(MailboxSyncState).where(
        MailboxSyncState.subscription_expires_at.is_not(None),
        MailboxSyncState.subscription_expires_at <= threshold,
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())