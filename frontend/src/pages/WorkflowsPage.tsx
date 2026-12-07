import { useState } from "react";
import { AppHeader } from "../components/AppHeader";
import {
  useCreateMcpConnection,
  useCreateWorkflow,
  useDeleteWorkflow,
  useMcpCatalog,
  useMcpConnections,
  useRunWorkflow,
  useUpdateWorkflow,
  useWorkflows,
} from "../hooks/useWorkflows";
import type { TriggerType, Workflow } from "../types/workflows";

export function WorkflowsPage() {
  const workflows = useWorkflows();
  const create = useCreateWorkflow();
  const update = useUpdateWorkflow();
  const remove = useDeleteWorkflow();
  const run = useRunWorkflow();
  const catalog = useMcpCatalog();
  const connections = useMcpConnections();
  const createMcp = useCreateMcpConnection();

  const [flash, setFlash] = useState<string | null>(null);
  const [draft, setDraft] = useState({
    name: "",
    instructions: "",
    trigger_type: "email_ingest" as TriggerType,
    cron_expression: "0 8 * * *",
    priority: 50,
  });
  const [testEmailId, setTestEmailId] = useState("");
  const [mcpForm, setMcpForm] = useState({
    catalog_id: "github",
    display_name: "",
    endpoint_url: "",
    api_token: "",
  });

  async function handleCreate() {
    setFlash(null);
    try {
      await create.mutateAsync({
        ...draft,
        enabled: false,
      });
      setDraft({ name: "", instructions: "", trigger_type: "email_ingest", cron_expression: "0 8 * * *", priority: 50 });
      setFlash("Workflow created and compiled.");
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Create failed");
    }
  }

  async function toggleEnabled(workflow: Workflow) {
    setFlash(null);
    try {
      await update.mutateAsync({
        id: workflow.id,
        body: { enabled: !workflow.enabled },
      });
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Update failed");
    }
  }

  async function handleMcpConnect() {
    setFlash(null);
    const config: Record<string, string> = {};
    if (mcpForm.api_token) {
      config[mcpForm.catalog_id === "slack" ? "bot_token" : "api_token"] = mcpForm.api_token;
    }
    if (mcpForm.endpoint_url) config.sse_url = mcpForm.endpoint_url;
    try {
      await createMcp.mutateAsync({
        catalog_id: mcpForm.catalog_id,
        display_name: mcpForm.display_name || mcpForm.catalog_id,
        endpoint_url: mcpForm.endpoint_url || null,
        config,
        enabled: true,
      });
      setFlash("MCP connection saved.");
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "MCP connect failed");
    }
  }

  return (
    <div className="min-h-screen bg-surface-canvas text-white flex flex-col">
      <AppHeader />
      <main className="flex-1 p-6 max-w-4xl mx-auto w-full space-y-8">
        <div>
          <h1 className="text-lg font-semibold">Workflows & skills</h1>
          <p className="text-sm text-muted mt-1">
            Natural-language skills compile to steps using email tools and connected MCP servers.
          </p>
        </div>
        {flash && <p className="text-xs text-muted">{flash}</p>}

        <section className="space-y-3">
          <h2 className="text-sm font-medium">Your workflows</h2>
          {workflows.isLoading && <p className="text-sm text-muted">Loading…</p>}
          <ul className="space-y-2">
            {(workflows.data?.items ?? []).map(w => (
              <li
                key={w.id}
                className="rounded-lg border border-border bg-surface-elevated p-3 flex flex-wrap gap-3 items-start justify-between"
              >
                <div className="space-y-1 min-w-0 flex-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-medium text-sm">{w.name}</span>
                    {w.is_system && (
                      <span className="text-[10px] uppercase tracking-wide text-muted border border-border px-1 rounded">
                        system
                      </span>
                    )}
                    <span className="text-xs text-muted">
                      {w.trigger_type} · priority {w.priority}
                    </span>
                  </div>
                  <p className="text-xs text-muted line-clamp-2">{w.instructions}</p>
                  {w.compile_error && (
                    <p className="text-xs text-red-300">Compile error: {w.compile_error}</p>
                  )}
                </div>
                <div className="flex flex-wrap gap-2 items-center">
                  <label className="text-xs flex items-center gap-1">
                    <input
                      type="checkbox"
                      checked={w.enabled}
                      onChange={() => void toggleEnabled(w)}
                    />
                    Enabled
                  </label>
                  {!w.is_system && (
                    <button
                      type="button"
                      className="btn-ghost text-xs"
                      onClick={() => void remove.mutateAsync(w.id)}
                    >
                      Delete
                    </button>
                  )}
                  <button
                    type="button"
                    className="btn-ghost text-xs"
                    disabled={run.isPending}
                    onClick={() =>
                      void run.mutateAsync({
                        id: w.id,
                        body: testEmailId ? { email_id: testEmailId } : {},
                      })
                    }
                  >
                    Test run
                  </button>
                </div>
              </li>
            ))}
          </ul>
          <div className="flex gap-2 items-center">
            <input
              className="h-8 flex-1 max-w-xs px-2 rounded-md bg-surface-elevated border border-border text-xs"
              placeholder="Email ID for ingest test runs"
              value={testEmailId}
              onChange={e => setTestEmailId(e.target.value)}
            />
          </div>
        </section>

        <section className="rounded-lg border border-border bg-surface-elevated p-4 space-y-3">
          <h2 className="text-sm font-medium">New workflow</h2>
          <input
            className="w-full h-9 px-3 rounded-md bg-surface-canvas border border-border text-sm"
            placeholder="Name"
            value={draft.name}
            onChange={e => setDraft(d => ({ ...d, name: e.target.value }))}
          />
          <select
            className="h-9 px-2 rounded-md bg-surface-canvas border border-border text-sm"
            value={draft.trigger_type}
            onChange={e =>
              setDraft(d => ({ ...d, trigger_type: e.target.value as TriggerType }))
            }
          >
            <option value="email_ingest">On email ingest</option>
            <option value="schedule">Scheduled</option>
            <option value="manual">Manual only</option>
          </select>
          {draft.trigger_type === "schedule" && (
            <input
              className="w-full h-9 px-3 rounded-md bg-surface-canvas border border-border text-sm"
              placeholder="Cron expression"
              value={draft.cron_expression}
              onChange={e => setDraft(d => ({ ...d, cron_expression: e.target.value }))}
            />
          )}
          <textarea
            className="w-full min-h-28 px-3 py-2 rounded-md bg-surface-canvas border border-border text-sm"
            placeholder="Instructions in natural language…"
            value={draft.instructions}
            onChange={e => setDraft(d => ({ ...d, instructions: e.target.value }))}
          />
          <button type="button" className="btn-ghost text-xs" disabled={create.isPending} onClick={() => void handleCreate()}>
            Create & compile
          </button>
        </section>

        <section className="space-y-3">
          <h2 className="text-sm font-medium">MCP integrations</h2>
          <div className="flex flex-wrap gap-2">
            {(catalog.data ?? []).map(item => (
              <span key={item.id} className="text-xs px-2 py-1 rounded border border-border">
                {item.display_name}
              </span>
            ))}
          </div>
          <ul className="text-xs text-muted space-y-1">
            {(connections.data ?? []).map(c => (
              <li key={c.id}>
                {c.display_name} ({c.catalog_id}) — {c.tool_manifest.length} tools
              </li>
            ))}
          </ul>
          <div className="grid gap-2 sm:grid-cols-2">
            <select
              className="h-9 px-2 rounded-md bg-surface-elevated border border-border text-sm"
              value={mcpForm.catalog_id}
              onChange={e => setMcpForm(f => ({ ...f, catalog_id: e.target.value }))}
            >
              <option value="github">GitHub</option>
              <option value="slack">Slack</option>
              <option value="custom_sse">Custom SSE</option>
            </select>
            <input
              className="h-9 px-3 rounded-md bg-surface-elevated border border-border text-sm"
              placeholder="Display name"
              value={mcpForm.display_name}
              onChange={e => setMcpForm(f => ({ ...f, display_name: e.target.value }))}
            />
            <input
              className="h-9 px-3 rounded-md bg-surface-elevated border border-border text-sm sm:col-span-2"
              placeholder="SSE URL (optional if set in server env)"
              value={mcpForm.endpoint_url}
              onChange={e => setMcpForm(f => ({ ...f, endpoint_url: e.target.value }))}
            />
            <input
              className="h-9 px-3 rounded-md bg-surface-elevated border border-border text-sm sm:col-span-2"
              placeholder="API / bot token"
              type="password"
              value={mcpForm.api_token}
              onChange={e => setMcpForm(f => ({ ...f, api_token: e.target.value }))}
            />
          </div>
          <button type="button" className="btn-ghost text-xs" onClick={() => void handleMcpConnect()}>
            Connect MCP
          </button>
        </section>
      </main>
    </div>
  );
}