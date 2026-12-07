import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { AppHeader } from "../components/AppHeader";
import { useGateway } from "../api/GatewayContext";

export function TeamsPage() {
  const gateway = useGateway();
  const [filter, setFilter] = useState<string>("");
  const chats = useQuery({ queryKey: ["teams-chats"], queryFn: () => gateway.listTeamsChats() });
  const messages = useQuery({
    queryKey: ["teams-messages", filter],
    queryFn: () =>
      gateway.listTeamsMessages({
        page: 1,
        page_size: 40,
        agent_status: filter || undefined,
      }),
  });

  return (
    <div className="min-h-screen bg-surface-canvas text-white flex flex-col">
      <AppHeader />
      <main className="flex-1 flex min-h-0">
        <aside className="w-64 border-r border-border p-3 overflow-y-auto">
          <h2 className="text-sm font-semibold mb-2">Chats</h2>
          {chats.isLoading && <p className="text-xs text-muted">Loading…</p>}
          <ul className="space-y-1">
            {(chats.data?.items ?? []).map(c => (
              <li key={c.chat_id} className="text-xs truncate text-muted">
                {c.topic || c.chat_id}
              </li>
            ))}
          </ul>
        </aside>
        <section className="flex-1 flex flex-col min-w-0">
          <div className="h-12 border-b border-border flex items-center gap-2 px-4">
            <select
              className="h-8 text-xs rounded-md bg-surface-elevated border border-border px-2"
              value={filter}
              onChange={e => setFilter(e.target.value)}
            >
              <option value="">All</option>
              <option value="needs_attention">Needs attention</option>
              <option value="draft_ready">Draft ready</option>
            </select>
          </div>
          <ul className="flex-1 overflow-y-auto divide-y divide-border">
            {(messages.data?.items ?? []).map(m => (
              <li key={m.message_id} className="p-4 hover:bg-surface-elevated/50">
                <div className="flex justify-between text-xs text-muted mb-1">
                  <span>{m.from_address || "Unknown"}</span>
                  <span>{m.agent_status}</span>
                </div>
                <p className="text-sm line-clamp-3">{m.body_text}</p>
              </li>
            ))}
          </ul>
        </section>
      </main>
    </div>
  );
}