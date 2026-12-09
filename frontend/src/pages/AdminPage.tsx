import { useAuth0 } from "@auth0/auth0-react";
import { useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { useGateway } from "../api/GatewayContext";
import { GatewayError } from "../api/gatewayClient";
import { useAdminStatistics } from "../hooks/useAdminStatistics";
import type { StatisticsWindow } from "../types/statistics";

const WINDOWS: StatisticsWindow[] = ["1h", "24h", "7d"];

const fmtInt = (n: number) => Math.round(n).toLocaleString();
const fmtMs = (n: number) => (n > 0 ? `${Math.round(n)} ms` : "–");
const fmtPct = (n: number) => `${(n * 100).toFixed(n > 0 && n < 0.01 ? 2 : 1)}%`;

/** Admin view of GET /admin/statistics: per-endpoint usage for every service. */
export function AdminPage() {
  const [window, setWindow] = useState<StatisticsWindow>("24h");
  const [service, setService] = useState<string>("all");
  const stats = useAdminStatistics(window);

  const services = stats.data?.services ?? [];
  const totals = useMemo(
    () =>
      services
        .map(s => {
          const requests = s.endpoints.reduce((sum, e) => sum + e.request_count, 0);
          const errors = s.endpoints.reduce((sum, e) => sum + e.request_count * e.error_rate, 0);
          return { id: s.service_id, requests, errorRate: requests ? errors / requests : 0 };
        })
        .sort((a, b) => b.requests - a.requests),
    [services],
  );
  const rows = useMemo(
    () =>
      services
        .filter(s => service === "all" || s.service_id === service)
        .flatMap(s => s.endpoints.map(e => ({ service: s.service_id, ...e })))
        .filter(r => r.request_count > 0)
        .sort((a, b) => b.request_count - a.request_count),
    [services, service],
  );
  const forbidden = stats.error instanceof GatewayError && stats.error.status === 403;

  return (
    <main className="flex-1 p-6 max-w-6xl mx-auto w-full space-y-4">
      <div className="flex items-end justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-lg font-semibold">Usage</h1>
          <p className="text-sm text-muted">Requests, errors and response times for every endpoint.</p>
        </div>
        <div className="flex gap-2 items-center">
          <select className="field h-8 text-xs w-auto" value={service} onChange={e => setService(e.target.value)}>
            <option value="all">All services</option>
            {services.map(s => (
              <option key={s.service_id} value={s.service_id}>
                {s.service_id}
              </option>
            ))}
          </select>
          {WINDOWS.map(w => (
            <button
              key={w}
              type="button"
              className={`text-xs px-2 py-1 rounded border ${
                w === window ? "border-white text-white" : "border-border text-muted hover:text-white"
              }`}
              onClick={() => setWindow(w)}
            >
              {w}
            </button>
          ))}
        </div>
      </div>

      {stats.isLoading && <p className="text-sm text-muted">Loading statistics…</p>}
      {forbidden && (
        <p className="text-sm text-red-400">
          Only administrators can see usage.
        </p>
      )}
      {stats.error && !forbidden && <p className="text-sm text-red-400">{stats.error.message}</p>}

      {stats.data && (
        <>
          <section className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="text-muted">
                <tr className="border-b border-border">
                  <th className="text-left font-medium py-2 pr-3">Service</th>
                  <th className="text-right font-medium py-2 px-3">Requests</th>
                  <th className="text-right font-medium py-2 pl-3">Errors</th>
                </tr>
              </thead>
              <tbody>
                {totals.map(t => (
                  <tr
                    key={t.id}
                    onClick={() => setService(service === t.id ? "all" : t.id)}
                    className={`border-b border-border/50 cursor-pointer hover:bg-surface-row-hover ${
                      service === t.id ? "text-white" : t.requests ? "" : "text-muted"
                    }`}
                  >
                    <td className="py-1.5 pr-3">{t.id}</td>
                    <td className="py-1.5 px-3 text-right tabular-nums">{fmtInt(t.requests)}</td>
                    <td className="py-1.5 pl-3 text-right tabular-nums">{fmtPct(t.errorRate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead className="text-muted">
                <tr className="border-b border-border">
                  <th className="text-left font-medium pr-3 py-2">Service</th>
                  <th className="text-left font-medium px-3 py-2">Endpoint</th>
                  <th className="text-right font-medium px-3 py-2">Requests</th>
                  <th className="text-left font-medium px-3 py-2">Status codes</th>
                  <th className="text-right font-medium px-3 py-2">Errors</th>
                  <th className="text-right font-medium px-3 py-2">p50</th>
                  <th className="text-right font-medium px-3 py-2">p95</th>
                </tr>
              </thead>
              <tbody>
                {rows.map(r => (
                  <tr key={`${r.service}${r.method}${r.route}`} className="border-b border-border/50">
                    <td className="pr-3 py-1.5 text-muted">{r.service}</td>
                    <td className="px-3 py-1.5 font-mono">
                      {r.method} {r.route}
                    </td>
                    <td className="px-3 py-1.5 text-right">{fmtInt(r.request_count)}</td>
                    <td className="px-3 py-1.5 text-muted">
                      {Object.entries(r.status_counts)
                        .filter(([, n]) => n >= 0.5)
                        .map(([code, n]) => `${code}×${fmtInt(n)}`)
                        .join("  ")}
                    </td>
                    <td className="px-3 py-1.5 text-right">{fmtPct(r.error_rate)}</td>
                    <td className="px-3 py-1.5 text-right">{fmtMs(r.latency_ms.p50)}</td>
                    <td className="px-3 py-1.5 text-right">{fmtMs(r.latency_ms.p95)}</td>
                  </tr>
                ))}
                {rows.length === 0 && (
                  <tr>
                    <td colSpan={7} className="px-3 py-4 text-muted">
                      No requests in this window.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </section>
          <p className="text-[11px] text-muted">
            Updated {new Date(stats.data.generated_at).toLocaleTimeString()}
          </p>
        </>
      )}
      {!forbidden && <ResetMyData />}
    </main>
  );
}

/** Admin -> wipe everything the app stores for this account, then sign out (for demo resets). */
function ResetMyData() {
  const gateway = useGateway();
  const queryClient = useQueryClient();
  const { logout } = useAuth0();
  const [confirmText, setConfirmText] = useState("");
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function handleReset() {
    setRunning(true);
    setMessage(null);
    try {
      const result = await gateway.resetMyData();
      if (!result.ok) {
        const failed = Object.entries(result.services)
          .filter(([, r]) => !r.ok)
          .map(([name]) => name);
        setMessage(`Some data couldn't be removed (${failed.join(", ")}). Try again.`);
        return;
      }
      queryClient.clear();
      try {
        window.localStorage.clear();
        window.sessionStorage.clear();
      } catch {
        /* storage unavailable */
      }
      await logout({ logoutParams: { returnTo: window.location.origin } });
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Couldn't reset your data.");
    } finally {
      setRunning(false);
    }
  }

  return (
    <section className="border-t border-border pt-6 space-y-2">
      <h2 className="text-sm font-semibold">Reset my data</h2>
      <p className="text-xs text-muted max-w-2xl">
        Removes everything this app has stored for your account: synced mail, drafts, connected
        accounts, workflows, memory, Teams and GitHub data, and this browser's saved settings. Your
        mail in Gmail or Outlook and your GitHub repositories are not changed. You'll be signed out.
      </p>
      <div className="flex items-center gap-2">
        <input
          className="h-8 w-48 px-2 rounded-md bg-surface-canvas border border-border text-xs"
          placeholder='Type "reset" to confirm'
          value={confirmText}
          onChange={e => setConfirmText(e.target.value)}
        />
        <button
          type="button"
          className="btn-ghost text-xs border-red-400/60 text-red-300 disabled:opacity-40"
          disabled={confirmText.trim().toLowerCase() !== "reset" || running}
          onClick={() => void handleReset()}
        >
          {running ? "Resetting…" : "Reset my data"}
        </button>
      </div>
      {message && <p className="text-xs text-red-400">{message}</p>}
    </section>
  );
}
