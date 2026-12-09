import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useAccounts, useConnectProvider, useDisconnectAccount } from "../hooks/useAccounts";
import { BackfillProgress } from "../components/accounts/BackfillProgress";
import { GithubRepoPicker } from "../components/accounts/GithubRepoPicker";
import type { ProviderName } from "../types/accounts";
import { CAPABILITY_LABELS, label } from "../lib/labels";
import {
  clampBackfillMaxMessages,
  DEFAULT_BACKFILL_MAX_MESSAGES,
  MAX_BACKFILL_MAX_MESSAGES,
  MIN_BACKFILL_MAX_MESSAGES,
  readBackfillMaxMessages,
  saveBackfillMaxMessages,
} from "../lib/backfillSettings";

export function AccountsPage() {
  const { data, isLoading, error, refetch } = useAccounts({
    refetchInterval: query =>
      (query.state.data?.items ?? []).some(
        a => a.status === "active" && !a.backfill_completed_at && !a.backfill_error,
      )
        ? 2000
        : false,
  });
  const connect = useConnectProvider();
  const disconnect = useDisconnectAccount();
  const [searchParams, setSearchParams] = useSearchParams();
  const [flash, setFlash] = useState<string | null>(null);
  const [backfillMaxInput, setBackfillMaxInput] = useState(() => String(readBackfillMaxMessages()));

  useEffect(() => {
    const connected = searchParams.get("connected");
    const provider = searchParams.get("provider");
    const err = searchParams.get("error");
    if (connected) {
      setFlash(provider === "github" ? `Connected ${connected}.` : `Connected ${connected}. Importing recent mail…`);
      void refetch();
      setSearchParams({}, { replace: true });
    } else if (err) {
      setFlash(`Couldn't connect: ${err}`);
      setSearchParams({}, { replace: true });
    }
  }, [searchParams, setSearchParams, refetch]);

  function resolveBackfillMaxForConnect(): number {
    const parsed = Number(backfillMaxInput);
    if (!Number.isFinite(parsed)) {
      const fallback = saveBackfillMaxMessages(DEFAULT_BACKFILL_MAX_MESSAGES);
      setBackfillMaxInput(String(fallback));
      return fallback;
    }
    const clamped = saveBackfillMaxMessages(Math.trunc(parsed));
    setBackfillMaxInput(String(clamped));
    return clamped;
  }

  async function handleConnect(provider: ProviderName) {
    setFlash(null);
    const backfillMaxMessages = resolveBackfillMaxForConnect();
    try {
      await connect.mutateAsync({ provider, backfillMaxMessages });
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Couldn't start connecting. Try again.");
    }
  }

  async function handleDisconnect(mailbox: string) {
    if (!confirm(`Disconnect ${mailbox}?`)) return;
    setFlash(null);
    try {
      await disconnect.mutateAsync(mailbox);
      setFlash(`Disconnected ${mailbox}`);
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Couldn't disconnect. Try again.");
    }
  }

  const accounts = data?.items ?? [];
  const githubConnected = accounts.some(a => a.provider === "github" && a.status === "active");

  return (
    <main className="flex-1 max-w-2xl mx-auto p-6 space-y-8 w-full">
      <h1 className="text-lg font-semibold">Accounts</h1>
      {flash && <p className="text-sm text-white/80">{flash}</p>}

      <section className="space-y-3">
        <div className="flex gap-2 flex-wrap">
          <button type="button" className="btn-primary" disabled={connect.isPending} onClick={() => handleConnect("microsoft")}>
            Connect Microsoft (mail, Teams)
          </button>
          <button type="button" className="btn-primary" disabled={connect.isPending} onClick={() => handleConnect("google")}>
            Connect Google (mail)
          </button>
          <button type="button" className="btn-primary" disabled={connect.isPending} onClick={() => handleConnect("github")}>
            Connect GitHub (issues)
          </button>
        </div>
        <label className="flex items-center gap-2 text-xs text-muted" htmlFor="backfill-max">
          Import the latest
          <input
            id="backfill-max"
            type="number"
            min={MIN_BACKFILL_MAX_MESSAGES}
            max={MAX_BACKFILL_MAX_MESSAGES}
            value={backfillMaxInput}
            onChange={e => setBackfillMaxInput(e.target.value)}
            onBlur={() => {
              const parsed = Number(backfillMaxInput);
              if (!Number.isFinite(parsed)) {
                setBackfillMaxInput(String(DEFAULT_BACKFILL_MAX_MESSAGES));
                return;
              }
              setBackfillMaxInput(String(clampBackfillMaxMessages(Math.trunc(parsed))));
            }}
            className="h-8 w-20 rounded-md bg-surface-canvas border border-border text-sm text-white px-2"
          />
          messages when connecting a mailbox
        </label>
      </section>

      <section>
        {isLoading && <p className="text-sm text-muted">Loading…</p>}
        {error && <p className="text-sm text-red-400">Couldn't load accounts.</p>}
        {!isLoading && !error && accounts.length === 0 && (
          <p className="text-sm text-muted">No accounts connected.</p>
        )}
        <ul className="divide-y divide-border border-y border-border">
          {accounts.map(account => (
            <li key={account.mailbox_email} className="py-3 flex justify-between gap-4 items-start">
              <div className="min-w-0 flex-1">
                <p className="font-medium truncate">{account.mailbox_email}</p>
                <p className="text-xs text-muted">
                  {[label({ google: "Google", microsoft: "Microsoft", github: "GitHub" }, account.provider),
                    ...(account.capabilities ?? []).map(c => label(CAPABILITY_LABELS, c))].join(" · ")}
                  {account.status !== "active" && <span className="text-red-400"> · {account.status}</span>}
                </p>
                <BackfillProgress account={account} />
                {account.backfill_error && <p className="text-xs text-red-400 mt-2">{account.backfill_error}</p>}
              </div>
              <button
                type="button"
                className="btn-ghost text-xs shrink-0"
                disabled={disconnect.isPending}
                onClick={() => handleDisconnect(account.mailbox_email)}
              >
                Disconnect
              </button>
            </li>
          ))}
        </ul>
      </section>

      {githubConnected && <GithubRepoPicker />}
    </main>
  );
}
