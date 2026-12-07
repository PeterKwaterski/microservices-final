CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE mcp_catalog (
    id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    connector_type TEXT NOT NULL,
    config_schema JSONB NOT NULL DEFAULT '{}'::jsonb,
    builtin_tools JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE TABLE workflows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,
    instructions TEXT NOT NULL DEFAULT '',
    trigger_type TEXT NOT NULL,
    cron_expression TEXT,
    timezone TEXT DEFAULT 'UTC',
    priority INTEGER NOT NULL DEFAULT 50,
    enabled BOOLEAN NOT NULL DEFAULT false,
    is_system BOOLEAN NOT NULL DEFAULT false,
    system_key TEXT,
    compiled_steps JSONB,
    compile_version INTEGER NOT NULL DEFAULT 1,
    compile_error TEXT,
    last_compiled_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT workflows_trigger_type_chk CHECK (trigger_type IN ('email_ingest', 'teams_ingest', 'github_ingest', 'schedule', 'manual')),
    CONSTRAINT workflows_system_key_uq UNIQUE (user_id, system_key)
);

CREATE INDEX workflows_user_trigger_enabled_idx
    ON workflows (user_id, trigger_type, enabled, priority);

CREATE TABLE user_mcp_connections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    catalog_id TEXT NOT NULL REFERENCES mcp_catalog (id),
    display_name TEXT NOT NULL,
    endpoint_url TEXT,
    encrypted_config TEXT,
    tool_manifest JSONB NOT NULL DEFAULT '[]'::jsonb,
    enabled BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX user_mcp_connections_user_idx ON user_mcp_connections (user_id, enabled);

CREATE TABLE briefing_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    workflow_id UUID REFERENCES workflows (id) ON DELETE SET NULL,
    generated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    narrative_markdown TEXT NOT NULL DEFAULT '',
    structured_payload JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX briefing_snapshots_user_generated_idx
    ON briefing_snapshots (user_id, generated_at DESC);

INSERT INTO mcp_catalog (id, display_name, description, connector_type, config_schema, builtin_tools) VALUES
(
    'builtin_email',
    'Email (built-in)',
    'Move mail, classify, draft replies, and publish context facts',
    'builtin',
    '{}'::jsonb,
    '[
        {"name": "email.get", "description": "Load email by id"},
        {"name": "email.classify_and_extract", "description": "Classify email and extract proposed facts"},
        {"name": "email.publish_facts", "description": "Publish facts to context pipeline"},
        {"name": "email.apply_category", "description": "Apply junk/draft_ready/needs_attention actions"},
        {"name": "email.list_summaries", "description": "List recent emails with optional folder semantic"},
        {"name": "email.aggregate_stats", "description": "Aggregate mailbox stats for briefing"},
        {"name": "context.query", "description": "Semantic search over user memory facts"},
        {"name": "llm.narrative_briefing", "description": "Generate markdown briefing from structured stats"},
        {"name": "briefing.save_snapshot", "description": "Persist briefing for the user"}
    ]'::jsonb
),
(
    'github',
    'GitHub',
    'GitHub MCP (issues, PRs) via SSE endpoint',
    'mcp_sse',
    '{"type":"object","properties":{"api_token":{"type":"string"},"sse_url":{"type":"string"}},"required":["api_token"]}'::jsonb,
    '[]'::jsonb
),
(
    'slack',
    'Slack',
    'Slack MCP (post messages) via SSE endpoint',
    'mcp_sse',
    '{"type":"object","properties":{"bot_token":{"type":"string"},"sse_url":{"type":"string"}},"required":["bot_token"]}'::jsonb,
    '[]'::jsonb
),
(
    'custom_sse',
    'Custom MCP (SSE)',
    'User-provided MCP server over HTTP/SSE',
    'mcp_sse',
    '{"type":"object","properties":{"sse_url":{"type":"string"},"headers":{"type":"object"}},"required":["sse_url"]}'::jsonb,
    '[]'::jsonb
);