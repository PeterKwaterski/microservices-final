from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKeyConstraint, Text, func, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class EmailSummary(Base):
    __tablename__ = 'email_summaries'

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