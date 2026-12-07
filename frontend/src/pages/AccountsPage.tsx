import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAccounts, useConnectProvider, useDisconnectAccount } from "../hooks/useAccounts";
import { GithubRepoPicker } from "../components/accounts/GithubRepoPicker";
import type { ProviderName } from "../types/accounts";

export function AccountsPage() {
  const { data, isLoading, error, refetch } = useAccounts();
  const connect = useConnectProvider();
  const disconnect = useDisconnectAccount();
  const [searchParams, setSearchParams] = useSearchParams();
  const [flash, setFlash] = useState<string | null>(null);

  useEffect(() => {
    const connected = searchParams.get("connected");
    const provider = searchParams.get("provider");
    const err = searchParams.get("error");
    if (connected) {
      setFlash(`Connected ${connected}${provider ? ` (${provider})` : ""}. Backfill may still be running.`);
      void refetch();
      setSearchParams({}, { replace: true });
    } else if (err) {
      setFlash(`Connection failed: ${err}`);
      setSearchParams({}, { replace: true });
    }
  }, [searchParams, setSearchParams, refetch]);

  async function handleConnect(provider: ProviderName) {
    setFlash(null);
    try {
      await connect.mutateAsync(provider);
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Could not start OAuth");
    }
  }

  async function handleDisconnect(mailbox: string) {
    if (!confirm(`Disconnect ${mailbox}?`)) return;
    setFlash(null);
    try {
      await disconnect.mutateAsync(mailbox);
      setFlash(`Disconnected ${mailbox}`);
    } catch (e) {
      setFlash(e instanceof Error ? e.message : "Disconnect failed");
    }
  }

  return (
    <div className="min-h-screen bg-surface-canvas text-white">
      <header className="h-12 flex items-center px-4 border-b border-border gap-4">
        <Link to="/mail" className="text-sm text-muted hover:text-white">
          ← Mail
        </Link>
        <h1 className="text-sm font-semibold">Connected accounts</h1>
      </header>
      <main className="max-w-2xl mx-auto p-6 space-y-6">
        {flash && <p className="text-sm text-white/80 bg-surface-elevated border border-border rounded px-3 py-2">{flash}</p>}
        <p className="text-sm text-muted">
          Microsoft connect enables mail and Teams chat. Google enables mail. GitHub enables workflow issue
          creation on repos you select below.
        </p>
        <div className="flex gap-3">
          <button
            type="button"
            className="btn-primary"
            disabled={connect.isPending}
            onClick={() => handleConnect("microsoft")}
          >
            Connect Microsoft (Mail + Teams)
          </button>
          <button
            type="button"
            className="btn-primary"
            disabled={connect.isPending}
            onClick={() => handleConnect("google")}
          >
            Connect Google
          </button>
          <button
            type="button"
            className="btn-primary"
            disabled={connect.isPending}
            onClick={() => handleConnect("github")}
          >
            Connect GitHub
          </button>
        </div>
        {isLoading && <p className="text-sm text-muted">Loading accounts…</p>}
        {error && <p className="text-sm text-red-400">Failed to load accounts</p>}
        <ul className="space-y-3">
          {(data?.items ?? []).map(account => (
            <li
              key={account.mailbox_email}
              className="rounded-lg border border-border bg-surface-elevated p-4 flex justify-between gap-4 items-start"
            >
              <div>
                <p className="font-medium">{account.mailbox_email}</p>
                <p className="text-xs text-muted capitalize">
                  {account.provider} · {account.status}
                  {account.capabilities?.length ? ` · ${account.capabilities.join(", ")}` : ""}
                  {account.backfill_completed_at ? " · sync ready" : " · backfill in progress"}
                </p>
                {account.backfill_error && (
                  <p className="text-xs text-red-400 mt-1">{account.backfill_error}</p>
                )}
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
        {!isLoading && (data?.items.length ?? 0) === 0 && (
          <p className="text-sm text-muted">No mailboxes connected yet.</p>
        )}
        <GithubRepoPicker />
      </main>
    </div>
  );
}