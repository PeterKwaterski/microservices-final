from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import EmailBody, EmailSummary, Thread


@dataclass(frozen=True)
class EmailListRow:
    summary: EmailSummary
    thread_id: UUID

@dataclass(frozen=True)
class EmailDetailRow:
    summary: EmailSummary
    body: EmailBody | None
    thread_id: UUID


@dataclass(frozen=True)
class ThreadRow:
    thread_id: UUID
    messages: list[EmailDetailRow]

def apply_list_filters(
    stmt: Select[tuple],
    user_id: str,
    folder: str | None,
    query: str | None,
) -> Select[tuple]:
    stmt = stmt.where(EmailSummary.user_id == user_id)

    needs_body_join = folder is not None or bool(query)
    if needs_body_join:
        stmt = stmt.outerjoin(
            EmailBody,
            and_(
                EmailBody.user_id == EmailSummary.user_id,
                EmailBody.email_id == EmailSummary.email_id,
            ),
        )

    if folder is not None:
        stmt = stmt.where(EmailBody.folder == folder)

    if query:
        pattern = f"%{query}%"
        stmt = stmt.where(
            or_(
                EmailSummary.subject.ilike(pattern),
                EmailSummary.snippet.ilike(pattern),
                EmailBody.body_text.ilike(pattern),
            )
        )

    return stmt


def thread_id_expression():
    thread_id_subq = (
        select(Thread.thread_id)
        .where(
            Thread.user_id == EmailSummary.user_id,
            Thread.email_id == EmailSummary.email_id,
        )
        .limit(1)
        .correlate(EmailSummary)
        .scalar_subquery()
    )
    return func.coalesce(thread_id_subq, EmailSummary.email_id)


async def get_emails(
    session: AsyncSession,
    user_id: str,
    page: int = 1,
    page_size: int = 20,
    folder: str | None = None,
    query: str | None = None,
) -> tuple[list[EmailListRow], int]:
    if page < 1:
        page = 1
    page_size = max(1, min(page_size, 100))

    count_stmt = select(func.count()).select_from(EmailSummary)
    count_stmt = apply_list_filters(count_stmt, user_id, folder, query)

    total_result = await session.execute(count_stmt)
    total = int(total_result.scalar_one())

    thread_id_expr = thread_id_expression()
    list_stmt = select(EmailSummary, thread_id_expr.label("thread_id")).select_from(
        EmailSummary
    )
    list_stmt = apply_list_filters(list_stmt, user_id, folder, query)
    list_stmt = (
        list_stmt.order_by(EmailSummary.received_at.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )

    result = await session.execute(list_stmt)
    rows = [
        EmailListRow(summary=summary, thread_id=thread_id)
        for summary, thread_id in result.all()
    ]
    return rows, total

async def get_email(
    session: AsyncSession,
    user_id: str,
    email_id: UUID,
) -> EmailDetailRow | None:
    thread_id_expr = thread_id_expression()
    summary_stmt = select(EmailSummary, thread_id_expr.label("thread_id")).where(
        EmailSummary.user_id == user_id,
        EmailSummary.email_id == email_id,
    )
    summary_result = await session.execute(summary_stmt)
    summary_row = summary_result.one_or_none()
    if summary_row is None:
        return None

    summary, thread_id = summary_row

    body_stmt = select(EmailBody).where(
        EmailBody.user_id == user_id,
        EmailBody.email_id == email_id,
    )
    body_result = await session.execute(body_stmt)
    body = body_result.scalar_one_or_none()

    return EmailDetailRow(summary=summary, body=body, thread_id=thread_id)


async def load_detail_rows(
    session: AsyncSession,
    user_id: str,
    email_ids: list[UUID],
    thread_id: UUID,
) -> list[EmailDetailRow]:
    if not email_ids:
        return []

    thread_id_expr = thread_id_expression()
    summaries_stmt = (
        select(EmailSummary, thread_id_expr.label("resolved_thread_id"))
        .where(
            EmailSummary.user_id == user_id,
            EmailSummary.email_id.in_(email_ids),
        )
        .order_by(EmailSummary.received_at.asc())
    )
    summaries_result = await session.execute(summaries_stmt)

    bodies_stmt = select(EmailBody).where(
        EmailBody.user_id == user_id,
        EmailBody.email_id.in_(email_ids),
    )
    bodies_result = await session.execute(bodies_stmt)
    bodies_by_id = {body.email_id: body for body in bodies_result.scalars().all()}

    rows: list[EmailDetailRow] = []
    for summary, resolved_thread_id in summaries_result.all():
        rows.append(
            EmailDetailRow(
                summary=summary,
                body=bodies_by_id.get(summary.email_id),
                thread_id=resolved_thread_id if resolved_thread_id is not None else thread_id,
            )
        )
    return rows


async def get_thread(
    session: AsyncSession,
    user_id: str,
    email_id: UUID,
) -> ThreadRow | None:
    anchor = await get_email(session, user_id, email_id)
    if anchor is None:
        return None

    thread_id = anchor.thread_id

    members_stmt = select(Thread.email_id).where(
        Thread.user_id == user_id,
        Thread.thread_id == thread_id,
    )
    members_result = await session.execute(members_stmt)
    member_ids = list(members_result.scalars().all())

    if not member_ids:
        return ThreadRow(thread_id=thread_id, messages=[anchor])

    if len(member_ids) == 1 and member_ids[0] == email_id:
        return ThreadRow(thread_id=thread_id, messages=[anchor])

    messages = await load_detail_rows(session, user_id, member_ids, thread_id)
    return ThreadRow(thread_id=thread_id, messages=messages)