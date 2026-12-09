from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from middleware.internal_auth import CallerContext
from repositories.emails_repo import (
    EmailDetailRow,
    EmailListRow,
    get_email,
    get_emails,
    get_thread,
    get_thread_by_thread_id,
)
from schemas.emails import EmailDetail, EmailListResponse, EmailSummary, ThreadResponse


def to_email_summary(row: EmailListRow) -> EmailSummary:
    summary = row.summary
    return EmailSummary(
        email_id=summary.email_id,
        thread_id=row.thread_id,
        subject=summary.subject or '',
        from_address=summary.from_address or '',
        to=summary.to_address or '',
        snippet=summary.snippet or '',
        received_at=summary.received_at,
        read=summary.read,
        connection_mailbox_email=summary.connection_mailbox_email,
        agent_category=summary.agent_category,
    )

def body_field(body, attr: str) -> str:
    if body is None:
        return ''
    value = getattr(body, attr)
    return value or ''


def mailbox_from_thread_messages(messages: list[EmailDetailRow]) -> str | None:
    if not messages:
        return None
    latest = messages[-1].summary
    return latest.connection_mailbox_email


def to_email_detail(row: EmailDetailRow) -> EmailDetail:
    summary = to_email_summary(
        EmailListRow(summary=row.summary, thread_id=row.thread_id)
    )
    body = row.body
    return EmailDetail(
        summary=summary,
        cc=body_field(body, 'cc'),
        bcc=body_field(body, 'bcc'),
        body_text=body_field(body, 'body_text'),
        body_html=body_field(body, 'body_html'),
        attachments=[],
    )

async def retrieve_emails(
    caller: CallerContext,
    session: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    folder: str | None = None,
    query: str | None = None,
    *,
    mailbox_email: str | None = None,
    folder_semantic: str | None = None,
) -> EmailListResponse:
    rows, total = await get_emails(
        session,
        caller.user_id,
        page=page,
        page_size=page_size,
        folder=folder,
        query=query,
        mailbox_email=mailbox_email,
        folder_semantic=folder_semantic,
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
    row = await get_email(session, caller.user_id, email_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Email not found')
    return to_email_detail(row)


async def retrieve_thread(
    caller: CallerContext,
    session: AsyncSession,
    email_id: UUID,
) -> ThreadResponse:
    row = await get_thread(session, caller.user_id, email_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Email not found')
    return ThreadResponse(
        thread_id=row.thread_id,
        messages=[to_email_detail(message) for message in row.messages],
        mailbox_email=mailbox_from_thread_messages(row.messages),
    )


async def retrieve_thread_by_thread_id(
    caller: CallerContext,
    session: AsyncSession,
    thread_id: UUID,
) -> ThreadResponse:
    row = await get_thread_by_thread_id(session, caller.user_id, thread_id)
    if row is None:
        raise HTTPException(status_code=404, detail='Thread not found')
    return ThreadResponse(
        thread_id=row.thread_id,
        messages=[to_email_detail(message) for message in row.messages],
        mailbox_email=mailbox_from_thread_messages(row.messages),
    )
