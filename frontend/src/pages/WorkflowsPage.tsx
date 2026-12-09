import { useState } from "react";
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
import { useEmails } from "../hooks/useEmails";
import { TRIGGER_LABELS, label } from "../lib/labels";

export function WorkflowsPage() {
  const workflows = useWorkflows();
  const create = useCreateWorkflow();
  const update = useUpdateWorkflow();
  const remove = useDeleteWorkflow();
  const run = useRunWorkflow();
  const catalog = useMcpCatalog();
  const connections = useMcpConnections();
  const createMcp = useCreateMcpConnection();
  const recentEmails = useEmails(null, null, null, 1);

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
      setFlash("Workflow created. Turn it on when you're ready.");
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Couldn't create the workflow.");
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
      setFlash(e instanceof Error ? e.message : "Couldn't update the workflow.");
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
      setFlash("Connected.");
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Couldn't connect.");
    }
  }

  return (
    <main className="flex-1 p-6 max-w-4xl mx-auto w-full space-y-8">
        <div>
          <h1 className="text-lg font-semibold">Workflows</h1>
          <p className="text-sm text-muted mt-1">
            Describe what should happen when something arrives, and the assistant does it.
          </p>
        </div>
        {flash && <p className="text-xs text-muted">{flash}</p>}

        <section className="space-y-3">
          {workflows.isLoading && <p className="text-sm text-muted">Loading…</p>}
          <ul className="divide-y divide-border border-y border-border">
            {(workflows.data?.items ?? []).map(w => (
              <li key={w.id} className="py-3 flex flex-wrap gap-3 items-start justify-between">
                <div className="space-y-1 min-w-0 flex-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-medium text-sm">{w.name}</span>
                    <span className="text-xs text-muted">
                      {label(TRIGGER_LABELS, w.trigger_type)}
                      {w.is_system ? " · built in" : ""}
                    </span>
                  </div>
                  <p className="text-xs text-muted line-clamp-2">{w.instructions}</p>
                  {w.compile_error && (
                    <p className="text-xs text-red-300">Couldn't turn these instructions into steps: {w.compile_error}</p>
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
                    Run now
                  </button>
                </div>
              </li>
            ))}
          </ul>
          <label className="flex gap-2 items-center text-xs text-muted">
            Email-triggered workflows run against
            <select
              className="h-8 flex-1 max-w-sm px-2 rounded-md bg-surface-elevated border border-border text-xs text-white"
              value={testEmailId}
              onChange={e => setTestEmailId(e.target.value)}
            >
              <option value="">no email</option>
              {(recentEmails.data?.items ?? []).slice(0, 15).map(e => (
                <option key={e.email_id} value={e.email_id}>
                  {e.subject || "(No subject)"}
                </option>
              ))}
            </select>
          </label>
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
            <option value="email_ingest">{TRIGGER_LABELS.email_ingest}</option>
            <option value="teams_ingest">{TRIGGER_LABELS.teams_ingest}</option>
            <option value="schedule">{TRIGGER_LABELS.schedule}</option>
            <option value="manual">{TRIGGER_LABELS.manual}</option>
          </select>
          {draft.trigger_type === "schedule" && (
            <input
              className="w-full h-9 px-3 rounded-md bg-surface-canvas border border-border text-sm"
              placeholder="Schedule as cron, e.g. 0 8 * * * for 8:00 daily"
              value={draft.cron_expression}
              onChange={e => setDraft(d => ({ ...d, cron_expression: e.target.value }))}
            />
          )}
          <textarea
            className="w-full min-h-28 px-3 py-2 rounded-md bg-surface-canvas border border-border text-sm"
            placeholder="e.g. When an email asks to meet, draft a reply with two times that work."
            value={draft.instructions}
            onChange={e => setDraft(d => ({ ...d, instructions: e.target.value }))}
          />
          <button type="button" className="btn-ghost text-xs" disabled={create.isPending} onClick={() => void handleCreate()}>
            Create workflow
          </button>
        </section>

        <section className="space-y-3">
          <h2 className="text-sm font-medium">Connected tools</h2>
          <p className="text-xs text-muted">Extra services the assistant can use in workflows.</p>
          {(connections.data ?? []).length > 0 && (
            <ul className="text-xs text-muted space-y-1">
              {(connections.data ?? []).map(c => (
                <li key={c.id}>
                  {c.display_name} · {c.tool_manifest.length} actions
                </li>
              ))}
            </ul>
          )}
          <div className="grid gap-2 sm:grid-cols-2">
            <select
              className="h-9 px-2 rounded-md bg-surface-elevated border border-border text-sm"
              value={mcpForm.catalog_id}
              onChange={e => setMcpForm(f => ({ ...f, catalog_id: e.target.value }))}
            >
              {(catalog.data ?? []).filter(item => item.id !== "builtin_email").map(item => (
                <option key={item.id} value={item.id}>
                  {item.display_name}
                </option>
              ))}
            </select>
            <input
              className="h-9 px-3 rounded-md bg-surface-elevated border border-border text-sm"
              placeholder="Name"
              value={mcpForm.display_name}
              onChange={e => setMcpForm(f => ({ ...f, display_name: e.target.value }))}
            />
            <input
              className="h-9 px-3 rounded-md bg-surface-elevated border border-border text-sm sm:col-span-2"
              placeholder="Server URL"
              value={mcpForm.endpoint_url}
              onChange={e => setMcpForm(f => ({ ...f, endpoint_url: e.target.value }))}
            />
            <input
              className="h-9 px-3 rounded-md bg-surface-elevated border border-border text-sm sm:col-span-2"
              placeholder="Access token"
              type="password"
              value={mcpForm.api_token}
              onChange={e => setMcpForm(f => ({ ...f, api_token: e.target.value }))}
            />
          </div>
          <button type="button" className="btn-ghost text-xs" onClick={() => void handleMcpConnect()}>
            Connect
          </button>
        </section>
    </main>
  );
}
