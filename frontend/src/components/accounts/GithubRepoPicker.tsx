import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useDeferredValue, useMemo, useState } from "react";
import { GatewayError } from "../../api/gatewayClient";
import { useGateway } from "../../api/GatewayContext";

export function GithubRepoPicker() {
  const gateway = useGateway();
  const queryClient = useQueryClient();
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<Record<string, { owner: string; repo: string; repo_id?: number }>>(
    {}
  );

  const granted = useQuery({ queryKey: ["github-repos"], queryFn: () => gateway.listGithubRepos() });
  // List repos straight away (most recently updated first) and filter as the user types.
  const search = useDeferredValue(query.trim());
  const browse = useQuery({
    queryKey: ["github-browse", search],
    queryFn: () => gateway.browseGithubRepos(search),
    placeholderData: previous => previous,
    retry: false,
  });
  const notConnected = browse.error instanceof GatewayError && [400, 401, 404].includes(browse.error.status);

  const save = useMutation({
    mutationFn: (repos: Array<{ owner: string; repo: string; repo_id?: number }>) =>
      gateway.setGithubRepos(repos),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["github-repos"] }),
  });

  const grantedKeys = useMemo(
    () => new Set((granted.data?.items ?? []).map(r => `${r.owner}/${r.repo}`)),
    [granted.data]
  );

  function toggle(owner: string, repo: string, repo_id?: number) {
    const key = `${owner}/${repo}`;
    setSelected(prev => {
      const next = { ...prev };
      if (next[key]) delete next[key];
      else next[key] = { owner, repo, repo_id };
      return next;
    });
  }

  async function saveSelection() {
    const fromGranted = (granted.data?.items ?? []).map(r => ({ owner: r.owner, repo: r.repo }));
    const merged = new Map(fromGranted.map(r => [`${r.owner}/${r.repo}`, r]));
    for (const row of Object.values(selected)) {
      merged.set(`${row.owner}/${row.repo}`, row);
    }
    await save.mutateAsync([...merged.values()]);
    setSelected({});
  }

  return (
    <section className="space-y-3">
      <h2 className="text-sm font-semibold">GitHub repositories</h2>
      <p className="text-xs text-muted">
        The assistant only reads and creates issues in the repos you select.
        {granted.data?.items?.length
          ? ` Selected: ${granted.data.items.map(r => `${r.owner}/${r.repo}`).join(", ")}.`
          : " None selected."}
      </p>
      <div className="flex gap-2">
        <input
          className="flex-1 h-9 rounded-md bg-surface-canvas border border-border px-2 text-sm"
          placeholder="Filter your repos…"
          value={query}
          onChange={e => setQuery(e.target.value)}
        />
        <button
          type="button"
          className="btn-primary text-xs"
          disabled={save.isPending || Object.keys(selected).length === 0}
          onClick={() => void saveSelection()}
        >
          Save
        </button>
      </div>
      {browse.isFetching && <p className="text-xs text-muted">Loading repos…</p>}
      {browse.error && (
        <p className="text-xs text-red-400">
          {notConnected ? "Connect GitHub to choose repos." : `Couldn't load repos: ${browse.error.message}`}
        </p>
      )}
      {browse.data && browse.data.items.length === 0 && (
        <p className="text-xs text-muted">No repos match “{search}”.</p>
      )}
      <ul className="max-h-48 overflow-y-auto space-y-1">
        {(browse.data?.items ?? []).map(r => {
          const key = `${r.owner}/${r.repo}`;
          const on = Boolean(selected[key]) || grantedKeys.has(key);
          return (
            <li key={key}>
              <label className="flex items-center gap-2 text-xs cursor-pointer">
                <input type="checkbox" checked={on} onChange={() => toggle(r.owner, r.repo, r.repo_id)} />
                <span>
                  {r.full_name}
                  {r.private ? " (private)" : ""}
                </span>
              </label>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
