import { AppHeader } from "../components/AppHeader";
import { useBriefing, useRefreshBriefing } from "../hooks/useBriefing";

export function BriefingPage() {
  const briefing = useBriefing();
  const refresh = useRefreshBriefing();
  const counts = (briefing.data?.structured_payload?.counts ?? {}) as Record<string, number>;

  return (
    <div className="min-h-screen bg-surface-canvas text-white flex flex-col">
      <AppHeader />
      <main className="flex-1 p-6 max-w-3xl mx-auto w-full">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-lg font-semibold">Daily briefing</h1>
            {briefing.data?.generated_at && (
              <p className="text-xs text-muted mt-1">
                Updated {new Date(briefing.data.generated_at).toLocaleString()}
              </p>
            )}
          </div>
          <button
            type="button"
            className="btn-ghost text-xs"
            disabled={refresh.isPending}
            onClick={() => void refresh.mutateAsync()}
          >
            {refresh.isPending ? "Refreshing…" : "Refresh now"}
          </button>
        </div>
        {Object.keys(counts).length > 0 && (
          <div className="flex flex-wrap gap-2 mb-4">
            {Object.entries(counts).map(([key, value]) => (
              <span
                key={key}
                className="text-xs px-2 py-1 rounded-md bg-surface-elevated border border-border"
              >
                {key}: {value}
              </span>
            ))}
          </div>
        )}
        {briefing.isLoading && <p className="text-sm text-muted">Loading briefing…</p>}
        {briefing.error && (
          <p className="text-sm text-red-300">
            {briefing.error instanceof Error ? briefing.error.message : "Failed to load briefing"}
          </p>
        )}
        <article className="prose prose-invert prose-sm max-w-none whitespace-pre-wrap text-sm leading-relaxed">
          {briefing.data?.narrative_markdown}
        </article>
      </main>
    </div>
  );
}