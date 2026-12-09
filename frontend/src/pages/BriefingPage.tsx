import { BriefingMarkdown } from "../components/BriefingMarkdown";
import { useBriefing, useRefreshBriefing } from "../hooks/useBriefing";

export function BriefingPage() {
  const briefing = useBriefing();
  const refresh = useRefreshBriefing();
  const payload = (briefing.data?.structured_payload ?? {}) as { email?: { counts?: Record<string, number> } };
  const counts = payload.email?.counts ?? {};
  const countLine = (
    [
      ["needs_attention", "need attention"],
      ["review", "drafts to review"],
      ["junk", "in junk"],
    ] as const
  )
    .filter(([key]) => (counts[key] ?? 0) > 0)
    .map(([key, text]) => `${counts[key]} ${text}`)
    .join(" · ");

  return (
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
            {refresh.isPending ? "Refreshing…" : "Refresh"}
          </button>
        </div>
        {countLine && <p className="text-sm text-muted mb-4">{countLine}</p>}
        {briefing.isLoading && <p className="text-sm text-muted">Loading briefing…</p>}
        {refresh.error && (
          <p className="text-sm text-red-300">
            {refresh.error instanceof Error ? refresh.error.message : "Couldn't refresh the briefing."}
          </p>
        )}
        {briefing.error && (
          <p className="text-sm text-red-300">
            {briefing.error instanceof Error ? briefing.error.message : "Couldn't load the briefing."}
          </p>
        )}
        {briefing.data?.narrative_markdown && (
          <article>
            <BriefingMarkdown markdown={briefing.data.narrative_markdown} />
          </article>
        )}
    </main>
  );
}
