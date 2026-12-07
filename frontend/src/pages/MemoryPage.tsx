import { useState } from "react";
import { AppHeader } from "../components/AppHeader";
import { useDeactivateFact, useMemoryCommand, useMemoryFacts } from "../hooks/useMemory";

export function MemoryPage() {
  const facts = useMemoryFacts();
  const deactivate = useDeactivateFact();
  const command = useMemoryCommand();
  const [instruction, setInstruction] = useState("");
  const [flash, setFlash] = useState<string | null>(null);

  async function handleCommand() {
    if (!instruction.trim()) return;
    setFlash(null);
    try {
      const result = await command.mutateAsync(instruction.trim());
      setInstruction("");
      setFlash(result.message || "Memory updated");
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Command failed");
    }
  }

  return (
    <div className="min-h-screen bg-surface-canvas text-white flex flex-col">
      <AppHeader />
      <main className="flex-1 p-6 max-w-3xl mx-auto w-full space-y-4">
        <h1 className="text-lg font-semibold">Memory</h1>
        <p className="text-sm text-muted">
          Facts learned by the assistant. Use natural language to correct or remove memories.
        </p>
        <div className="rounded-lg border border-border bg-surface-elevated p-3 space-y-2">
          <textarea
            className="w-full min-h-20 bg-transparent text-sm outline-none resize-y"
            placeholder='e.g. "Forget that I prefer Slack" or "Remember I work in CST"'
            value={instruction}
            onChange={e => setInstruction(e.target.value)}
          />
          <button
            type="button"
            className="btn-ghost text-xs"
            disabled={command.isPending}
            onClick={() => void handleCommand()}
          >
            Apply instruction
          </button>
          {flash && <p className="text-xs text-muted">{flash}</p>}
        </div>
        {facts.isLoading && <p className="text-sm text-muted">Loading facts…</p>}
        <ul className="space-y-2">
          {(facts.data?.items ?? []).map(fact => (
            <li
              key={fact.id}
              className="rounded-lg border border-border bg-surface-elevated p-3 flex gap-3 justify-between"
            >
              <div>
                <span className="text-xs text-muted uppercase">{fact.fact_type}</span>
                <p className="text-sm mt-1">{fact.summary}</p>
                {fact.entity && <p className="text-xs text-muted mt-1">Entity: {fact.entity}</p>}
              </div>
              <button
                type="button"
                className="btn-ghost text-xs shrink-0"
                disabled={deactivate.isPending}
                onClick={() => void deactivate.mutateAsync(fact.id)}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}