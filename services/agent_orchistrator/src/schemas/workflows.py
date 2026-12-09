from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

TriggerType = Literal['email_ingest', 'teams_ingest', 'github_ingest', 'schedule', 'manual']


class WorkflowStep(BaseModel):
    id: str
    type: Literal['tool'] = 'tool'
    tool: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    when: str | None = None


class CompiledWorkflow(BaseModel):
    version: int = 1
    tools_available: list[str] = Field(default_factory=list)
    steps: list[WorkflowStep] = Field(default_factory=list)


class WorkflowCreate(BaseModel):
    name: str
    instructions: str = ''
    trigger_type: TriggerType
    cron_expression: str | None = None
    timezone: str | None = 'UTC'
    priority: int = 50
    enabled: bool = False


class WorkflowUpdate(BaseModel):
    name: str | None = None
    instructions: str | None = None
    trigger_type: TriggerType | None = None
    cron_expression: str | None = None
    timezone: str | None = None
    priority: int | None = None
    enabled: bool | None = None


class WorkflowResponse(BaseModel):
    id: UUID
    user_id: str
    name: str
    instructions: str
    trigger_type: TriggerType
    cron_expression: str | None
    timezone: str | None
    priority: int
    enabled: bool
    is_system: bool
    system_key: str | None
    compiled_steps: dict[str, Any] | None
    compile_error: str | None
    last_compiled_at: datetime | None
    created_at: datetime
    updated_at: datetime


class WorkflowListResponse(BaseModel):
    items: list[WorkflowResponse]


class WorkflowRunRequest(BaseModel):
    email_id: str | None = None
    mailbox_email: str | None = None


class McpCatalogItem(BaseModel):
    id: str
    display_name: str
    description: str
    connector_type: str
    config_schema: dict[str, Any]
    builtin_tools: list[dict[str, Any]]


class McpConnectionCreate(BaseModel):
    catalog_id: str
    display_name: str
    endpoint_url: str | None = None
    config: dict[str, str] = Field(default_factory=dict)
    enabled: bool = True


class McpConnectionResponse(BaseModel):
    id: UUID
    catalog_id: str
    display_name: str
    endpoint_url: str | None
    enabled: bool
    tool_manifest: list[dict[str, Any]]


class BriefingLatestResponse(BaseModel):
    narrative_markdown: str
    structured_payload: dict[str, Any]
    generated_at: datetime | None


class MemoryCommandRequest(BaseModel):
    instruction: str


class MemoryCommandResponse(BaseModel):
    deactivated_ids: list[UUID] = Field(default_factory=list)
    proposed_count: int = 0
    message: str = ''
