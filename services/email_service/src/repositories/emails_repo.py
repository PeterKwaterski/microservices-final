from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import EmailBody, EmailSummary, Thread


@dataclass(frozen=True)
class EmailListRow:
    summary: EmailSummary
    thread_id: UUID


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