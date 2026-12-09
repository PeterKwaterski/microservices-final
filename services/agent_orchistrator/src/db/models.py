from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class McpCatalog(Base):
    __tablename__ = 'mcp_catalog'

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    connector_type: Mapped[str] = mapped_column(Text, nullable=False)
    config_schema: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    builtin_tools: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, default=list)


class Workflow(Base):
    __tablename__ = 'workflows'
    __table_args__ = (
        Index(
            'workflows_user_trigger_enabled_idx',
            'user_id',
            'trigger_type',
            'enabled',
            'priority',
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    trigger_type: Mapped[str] = mapped_column(Text, nullable=False)
    cron_expression: Mapped[str | None] = mapped_column(Text, nullable=True)
    timezone: Mapped[str | None] = mapped_column(Text, nullable=True, server_default=text("'UTC'"))
    priority: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('50'))
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('false'))
    system_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    compiled_steps: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    compile_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text('1'))
    compile_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_compiled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class UserMcpConnection(Base):
    __tablename__ = 'user_mcp_connections'

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(Text, nullable=False)
    catalog_id: Mapped[str] = mapped_column(Text, ForeignKey('mcp_catalog.id'), nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    endpoint_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_config: Mapped[str | None] = mapped_column(Text, nullable=True)
    tool_manifest: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, default=list)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text('true'))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class BriefingSnapshot(Base):
    __tablename__ = 'briefing_snapshots'

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(Text, nullable=False)
    workflow_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey('workflows.id', ondelete='SET NULL'), nullable=True
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    narrative_markdown: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    structured_payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
