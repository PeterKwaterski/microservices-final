from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKeyConstraint, Index, Integer, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class EmailConnection(Base):
    __tablename__ = 'email_connections'

    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    mailbox_email: Mapped[str] = mapped_column(Text, primary_key=True)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'active'"))
    encrypted_refresh_token: Mapped[str] = mapped_column(Text, nullable=False)
    encrypted_access_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    access_token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    provider_account_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    backfill_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    backfill_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    backfill_max_messages: Mapped[int | None] = mapped_column(Integer, nullable=True)
    backfill_imported_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text('0')
    )
    backfill_target_count: Mapped[int | None] = mapped_column(Integer, nullable=True)


class EmailSummary(Base):
    __tablename__ = 'email_summaries'
    __table_args__ = (
        Index(
            'email_summaries_provider_message_uq',
            'user_id',
            'connection_mailbox_email',
            'provider_message_id',
            unique=True,
            postgresql_where=text('provider_message_id IS NOT NULL'),
        ),
    )

    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    email_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text('gen_random_uuid()'),
    )
    subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    from_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    to_address: Mapped[str | None] = mapped_column('to', Text, nullable=True)
    snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    read: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))
    connection_mailbox_email: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # What the agent decided: junk | needs_attention | draft_ready (NULL = not classified yet).
    agent_category: Mapped[str | None] = mapped_column(Text, nullable=True)

    body: Mapped[EmailBody | None] = relationship(back_populates='summary', uselist=False)


class EmailBody(Base):
    __tablename__ = 'emails'
    __table_args__ = (
        ForeignKeyConstraint(
            ['user_id', 'email_id'],
            ['email_summaries.user_id', 'email_summaries.email_id'],
        ),
    )

    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    email_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    folder: Mapped[str | None] = mapped_column(Text, nullable=True)
    cc: Mapped[str | None] = mapped_column(Text, nullable=True)
    bcc: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_html: Mapped[str | None] = mapped_column(Text, nullable=True)

    summary: Mapped[EmailSummary] = relationship(back_populates='body', uselist=False)


class OutboxEvent(Base):
    __tablename__ = 'outbox_events'
    __table_args__ = (
        Index(
            'outbox_events_unpublished_idx',
            'created_at',
            postgresql_where=text('published_at IS NULL'),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text('gen_random_uuid()'),
    )
    aggregate_type: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class MailboxSyncState(Base):
    __tablename__ = 'mailbox_sync_state'
    __table_args__ = (
        ForeignKeyConstraint(
            ['user_id', 'mailbox_email'],
            ['email_connections.user_id', 'email_connections.mailbox_email'],
        ),
    )

    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    mailbox_email: Mapped[str] = mapped_column(Text, primary_key=True)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    gmail_history_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    watch_expiration: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    graph_subscription_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    graph_delta_link: Mapped[str | None] = mapped_column(Text, nullable=True)
    graph_client_state: Mapped[str | None] = mapped_column(Text, nullable=True)
    subscription_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_webhook_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProviderThreadKey(Base):
    __tablename__ = 'provider_thread_keys'

    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    connection_mailbox_email: Mapped[str] = mapped_column(Text, primary_key=True)
    provider_thread_key: Mapped[str] = mapped_column(Text, primary_key=True)
    thread_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)


class Thread(Base):
    __tablename__ = 'threads'
    __table_args__ = (
        ForeignKeyConstraint(
            ['user_id', 'email_id'],
            ['email_summaries.user_id', 'email_summaries.email_id'],
        ),
    )

    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    thread_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    email_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)


class AgentMailFailure(Base):
    __tablename__ = 'agent_mail_failures'
    __table_args__ = (
        Index(
            'agent_mail_failures_open_uq',
            'user_id',
            'email_id',
            'action',
            unique=True,
            postgresql_where=text('resolved_at IS NULL'),
        ),
        Index(
            'agent_mail_failures_pending_idx',
            'next_retry_at',
            postgresql_where=text('resolved_at IS NULL'),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text('gen_random_uuid()'),
    )
    user_id: Mapped[str] = mapped_column(Text, nullable=False)
    email_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    mailbox_email: Mapped[str | None] = mapped_column(Text, nullable=True)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default=text("'{}'"))
    error: Mapped[str] = mapped_column(Text, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('0'))
    next_retry_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Draft(Base):
    __tablename__ = 'drafts'

    user_id: Mapped[str] = mapped_column(Text, primary_key=True)
    draft_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text('gen_random_uuid()'),
    )
    thread_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    reply_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    to_address: Mapped[str | None] = mapped_column('to', Text, nullable=True)
    cc: Mapped[str | None] = mapped_column(Text, nullable=True)
    bcc: Mapped[str | None] = mapped_column(Text, nullable=True)
    subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    send_status: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'idle'")
    )
    send_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_provider_message_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    send_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
