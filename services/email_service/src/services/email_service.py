from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from middleware.internal_auth import CallerContext
from repositories.emails_repo import EmailListRow, get_emails
from schemas.emails import EmailDetail, EmailListResponse, EmailSummary, ThreadResponse


def to_email_summary(row: EmailListRow) -> EmailSummary:
    summary = row.summary
    return EmailSummary(
        email_id=summary.email_id,
        thread_id=row.thread_id,
        subject=summary.subject or "",
        from_address=summary.from_address or "",
        to=summary.to_address or "",
        snippet=summary.snippet or "",
        received_at=summary.received_at,
        read=summary.read,
    )


async def retrieve_emails(
    caller: CallerContext,
    session: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    folder: str | None = None,
    query: str | None = None,
) -> EmailListResponse:
    rows, total = await get_emails(
        session,
        caller.user_id,
        page=page,
        page_size=page_size,
        folder=folder,
        query=query,
    )
    return EmailListResponse(
        items=[to_email_summary(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


async def retrieve_email(
    caller: CallerContext,
    session: AsyncSession,
    email_id: UUID,
) -> EmailDetail:
    raise NotImplementedError


async def retrieve_thread(
    caller: CallerContext,
    session: AsyncSession,
    email_id: UUID,
) -> ThreadResponse:
    raise NotImplementedError