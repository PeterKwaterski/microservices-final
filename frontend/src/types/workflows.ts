export type TriggerType =
  | "email_ingest"
  | "teams_ingest"
  | "github_ingest"
  | "schedule"
  | "manual";

export type Workflow = {
  id: string;
  user_id: string;
  name: string;
  instructions: string;
  trigger_type: TriggerType;
  cron_expression: string | null;
  timezone: string | null;
  priority: number;
  enabled: boolean;
  is_system: boolean;
  system_key: string | null;
  compiled_steps: Record<string, unknown> | null;
  compile_error: string | null;
  last_compiled_at: string | null;
  created_at: string;
  updated_at: string;
};

export type WorkflowListResponse = { items: Workflow[] };

export type McpCatalogItem = {
  id: string;
  display_name: string;
  description: string;
  connector_type: string;
  config_schema: Record<string, unknown>;
  builtin_tools: Array<Record<string, unknown>>;
};

export type McpConnection = {
  id: string;
  catalog_id: string;
  display_name: string;
  endpoint_url: string | null;
  enabled: boolean;
  tool_manifest: Array<{ name: string; description?: string }>;
};

export type BriefingLatest = {
  narrative_markdown: string;
  structured_payload: Record<string, unknown>;
  generated_at: string | null;
};

export type MemoryFact = {
  id: string;
  fact_type: string;
  summary: string;
  entity: string | null;
  source: string;
  created_at: string;
};

export type MemoryFactsResponse = {
  items: MemoryFact[];
  total: number;
  page: number;
  page_size: number;
};
