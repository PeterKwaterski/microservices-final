import type { ConnectionSummary } from "../../types/accounts";

type BackfillProgressProps = {
  account: ConnectionSummary;
};

function hasMailCapability(account: ConnectionSummary): boolean {
  return (account.capabilities ?? []).includes("mail");
}

export function BackfillProgress({ account }: BackfillProgressProps) {
  if (!hasMailCapability(account)) return null;

  const imported = account.backfill_imported_count ?? 0;
  const workerStarted = account.backfill_target_count != null;
  const target = workerStarted
    ? account.backfill_target_count
    : account.backfill_max_messages ?? null;
  const failed = Boolean(account.backfill_error);
  const done = Boolean(account.backfill_completed_at) && !failed;
  const active = !failed && !done;
  const queued = active && !workerStarted && target != null;
  if (done) return null;

  let percent: number | null = null;
  if (done) {
    percent = 100;
  } else if (failed) {
    percent = target && target > 0 ? Math.min(100, Math.round((imported / target) * 100)) : 0;
  } else if (workerStarted && target != null && target > 0) {
    percent = Math.min(99, Math.round((imported / target) * 100));
    if (imported >= target) percent = 99;
  }

  const barClass = failed
    ? "bg-red-500"
    : done
      ? "bg-emerald-500"
      : "bg-white/90";

  const label = failed
    ? "Import failed"
    : queued
        ? "Starting import…"
        : workerStarted && target != null && target > 0
          ? `Importing mail… ${imported} of ${target}`
          : `Importing mail… ${imported} message${imported === 1 ? "" : "s"}`;

  return (
    <div className="mt-3 space-y-1.5" role="status" aria-live="polite">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs text-muted">{label}</span>
        {percent != null && <span className="text-xs text-muted tabular-nums">{percent}%</span>}
      </div>
      <div className="h-2 rounded-full bg-surface-canvas border border-border overflow-hidden">
        {percent != null ? (
          <div
            className={`h-full transition-[width] duration-500 ease-out ${barClass}`}
            style={{ width: `${percent}%` }}
          />
        ) : (
          <div className={`h-full w-2/5 ${barClass} opacity-70 animate-pulse`} />
        )}
      </div>
      {active && target == null && (
        <p className="text-[11px] text-muted">Importing all mail. Large mailboxes take a while.</p>
      )}
    </div>
  );
}
