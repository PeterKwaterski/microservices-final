from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import Select, and_, func, not_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import EmailBody, EmailSummary, ProviderThreadKey, Thread
from providers.types import IngestedMessage
from services.ingest_types import IngestChange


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
    *,
    mailbox_email: str | None = None,
    folder_semantic: str | None = None,
) -> Select[tuple]:
    from services.folder_semantic import (
        resolve_semantic_folder_names,
        semantic_excluded_folder_names,
    )

    stmt = stmt.where(
        EmailSummary.user_id == user_id,
        EmailSummary.deleted_at.is_(None),
    )

    if mailbox_email:
        stmt = stmt.where(EmailSummary.connection_mailbox_email == mailbox_email)

    needs_body_join = (
        folder is not None or folder_semantic is not None or bool(query)
    )
    if needs_body_join:
        stmt = stmt.outerjoin(
            EmailBody,
            and_(
                EmailBody.user_id == EmailSummary.user_id,
                EmailBody.email_id == EmailSummary.email_id,
            ),
        )

    if folder_semantic is not None:
        semantic = folder_semantic  # type: FolderSemantic
        include_names = resolve_semantic_folder_names(semantic)  # type: ignore[arg-type]
        if include_names:
            stmt = stmt.where(EmailBody.folder.in_(include_names))
        excluded = semantic_excluded_folder_names(semantic)  # type: ignore[arg-type]
        if excluded:
            stmt = stmt.where(
                or_(
                    EmailBody.folder.is_(None),
                    not_(EmailBody.folder.in_(excluded)),
                )
            )
        if semantic == 'needs_attention':
            stmt = stmt.where(EmailSummary.agent_category == 'needs_attention')
    elif folder is not None:
        stmt = stmt.where(EmailBody.folder == folder)

    if query:
        pattern = f'%{query}%'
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


async def resolve_thread_id(
    session: AsyncSession,
    user_id: str,
    connection_mailbox_email: str,
    provider_thread_key: str | None,
) -> UUID:
    if not provider_thread_key:
        return uuid4()
    stmt = select(ProviderThreadKey).where(
        ProviderThreadKey.user_id == user_id,
        ProviderThreadKey.connection_mailbox_email == connection_mailbox_email,
        ProviderThreadKey.provider_thread_key == provider_thread_key,
    )
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing is not None:
        return existing.thread_id
    thread_id = uuid4()
    session.add(
        ProviderThreadKey(
            user_id=user_id,
            connection_mailbox_email=connection_mailbox_email,
            provider_thread_key=provider_thread_key,
            thread_id=thread_id,
        )
    )
    await session.flush()
    return thread_id


@dataclass(frozen=True)
class UpsertIngestedResult:
    email_id: UUID
    change: IngestChange


def _summary_fields_differ(existing: EmailSummary, message: IngestedMessage) -> bool:
    return any(
        [
            existing.subject != message.subject,
            existing.from_address != message.from_address,
            existing.to_address != message.to_address,
            existing.snippet != message.snippet,
            existing.read != message.read,
            existing.received_at != message.received_at,
        ]
    )


def _body_fields_differ(body: EmailBody | None, message: IngestedMessage) -> bool:
    if body is None:
        return True
    return any(
        [
            body.folder != message.folder,
            body.cc != message.cc,
            body.bcc != message.bcc,
            body.body_text != message.body_text,
            body.body_html != message.body_html,
        ]
    )


async def _load_body(
    session: AsyncSession,
    user_id: str,
    email_id: UUID,
) -> EmailBody | None:
    stmt = select(EmailBody).where(
        EmailBody.user_id == user_id,
        EmailBody.email_id == email_id,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def upsert_ingested_message(
    session: AsyncSession,
    user_id: str,
    connection_mailbox_email: str,
    message: IngestedMessage,
) -> UpsertIngestedResult:
    if message.provider_message_id:
        existing_stmt = select(EmailSummary).where(
            EmailSummary.user_id == user_id,
            EmailSummary.connection_mailbox_email == connection_mailbox_email,
            EmailSummary.provider_message_id == message.provider_message_id,
        )
        existing_result = await session.execute(existing_stmt)
        existing = existing_result.scalar_one_or_none()
        if existing is not None:
            body = await _load_body(session, user_id, existing.email_id)
            was_deleted = existing.deleted_at is not None
            summary_changed = _summary_fields_differ(existing, message) or was_deleted
            body_changed = _body_fields_differ(body, message)
            if not summary_changed and not body_changed:
                return UpsertIngestedResult(email_id=existing.email_id, change='unchanged')

            if summary_changed:
                existing.subject = message.subject
                existing.from_address = message.from_address
                existing.to_address = message.to_address
                existing.snippet = message.snippet
                existing.received_at = message.received_at
                existing.read = message.read
                if was_deleted:
                    existing.deleted_at = None

            if body_changed:
                if body is None:
                    session.add(
                        EmailBody(
                            user_id=user_id,
                            email_id=existing.email_id,
                            folder=message.folder,
                            cc=message.cc,
                            bcc=message.bcc,
                            body_text=message.body_text,
                            body_html=message.body_html,
                        )
                    )
                else:
                    body.folder = message.folder
                    body.cc = message.cc
                    body.bcc = message.bcc
                    body.body_text = message.body_text
                    body.body_html = message.body_html

            await session.flush()
            return UpsertIngestedResult(email_id=existing.email_id, change='updated')

    email_id = uuid4()
    summary = EmailSummary(
        user_id=user_id,
        email_id=email_id,
        connection_mailbox_email=connection_mailbox_email,
        provider_message_id=message.provider_message_id,
        subject=message.subject,
        from_address=message.from_address,
        to_address=message.to_address,
        snippet=message.snippet,
        received_at=message.received_at,
        read=message.read,
    )
    session.add(summary)
    session.add(
        EmailBody(
            user_id=user_id,
            email_id=email_id,
            folder=message.folder,
            cc=message.cc,
            bcc=message.bcc,
            body_text=message.body_text,
            body_html=message.body_html,
        )
    )
    thread_id = await resolve_thread_id(
        session,
        user_id,
        connection_mailbox_email,
        message.provider_thread_key,
    )
    session.add(
        Thread(
            user_id=user_id,
            thread_id=thread_id,
            email_id=email_id,
        )
    )
    await session.flush()
    return UpsertIngestedResult(email_id=email_id, change='inserted')


@dataclass(frozen=True)
class SoftDeleteResult:
    email_id: UUID | None
    deleted: bool


@dataclass(frozen=True)
class UpdateFolderResult:
    updated: bool
    provider_message_id: str | None
    mailbox_email: str | None
    previous_folder: str | None


async def update_email_folder(
    session: AsyncSession,
    user_id: str,
    email_id: UUID,
    folder: str,
) -> UpdateFolderResult | None:
    summary_stmt = select(EmailSummary).where(
        EmailSummary.user_id == user_id,
        EmailSummary.email_id == email_id,
        EmailSummary.deleted_at.is_(None),
    )
    summary_result = await session.execute(summary_stmt)
    summary = summary_result.scalar_one_or_none()
    if summary is None:
        return None
    body = await _load_body(session, user_id, email_id)
    previous_folder = body.folder if body else None
    if body is None:
        body = EmailBody(user_id=user_id, email_id=email_id, folder=folder)
        session.add(body)
        updated = True
    elif body.folder != folder:
        body.folder = folder
        updated = True
    else:
        updated = False
    await session.flush()
    return UpdateFolderResult(
        updated=updated,
        provider_message_id=summary.provider_message_id,
        mailbox_email=summary.connection_mailbox_email,
        previous_folder=previous_folder,
    )


async def soft_delete_message(
    session: AsyncSession,
    user_id: str,
    connection_mailbox_email: str,
    provider_message_id: str,
) -> SoftDeleteResult:
    stmt = select(EmailSummary).where(
        EmailSummary.user_id == user_id,
        EmailSummary.connection_mailbox_email == connection_mailbox_email,
        EmailSummary.provider_message_id == provider_message_id,
        EmailSummary.deleted_at.is_(None),
    )
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing is None:
        return SoftDeleteResult(email_id=None, deleted=False)
    existing.deleted_at = datetime.now(UTC)
    await session.flush()
    return SoftDeleteResult(email_id=existing.email_id, deleted=True)


async def get_emails(
    session: AsyncSession,
    user_id: str,
    page: int = 1,
    page_size: int = 20,
    folder: str | None = None,
    query: str | None = None,
    *,
    mailbox_email: str | None = None,
    folder_semantic: str | None = None,
) -> tuple[list[EmailListRow], int]:
    if page < 1:
        page = 1
    page_size = max(1, min(page_size, 100))

    count_stmt = select(func.count()).select_from(EmailSummary)
    count_stmt = apply_list_filters(
        count_stmt,
        user_id,
        folder,
        query,
        mailbox_email=mailbox_email,
        folder_semantic=folder_semantic,
    )

    total_result = await session.execute(count_stmt)
    total = int(total_result.scalar_one())

    thread_id_expr = thread_id_expression()
    list_stmt = select(EmailSummary, thread_id_expr.label('thread_id')).select_from(
        EmailSummary
    )
    list_stmt = apply_list_filters(
        list_stmt,
        user_id,
        folder,
        query,
        mailbox_email=mailbox_email,
        folder_semantic=folder_semantic,
    )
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
    summary_stmt = select(EmailSummary, thread_id_expr.label('thread_id')).where(
        EmailSummary.user_id == user_id,
        EmailSummary.email_id == email_id,
        EmailSummary.deleted_at.is_(None),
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
        select(EmailSummary, thread_id_expr.label('resolved_thread_id'))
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


async def get_thread_by_thread_id(
    session: AsyncSession,
    user_id: str,
    thread_id: UUID,
) -> ThreadRow | None:
    members_stmt = select(Thread.email_id).where(
        Thread.user_id == user_id,
        Thread.thread_id == thread_id,
    )
    members_result = await session.execute(members_stmt)
    member_ids = list(members_result.scalars().all())
    if not member_ids:
        return None
    messages = await load_detail_rows(session, user_id, member_ids, thread_id)
    if not messages:
        return None
    return ThreadRow(thread_id=thread_id, messages=messages)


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
