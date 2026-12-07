import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { useGateway } from "../../api/GatewayContext";

export function GithubRepoPicker() {
  const gateway = useGateway();
  const queryClient = useQueryClient();
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<Record<string, { owner: string; repo: string; repo_id?: number }>>(
    {}
  );

  const granted = useQuery({ queryKey: ["github-repos"], queryFn: () => gateway.listGithubRepos() });
  const browse = useQuery({
    queryKey: ["github-browse", query],
    queryFn: () => gateway.browseGithubRepos(query),
    enabled: query.length >= 2,
  });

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
    <section className="rounded-lg border border-border bg-surface-elevated p-4 space-y-3">
      <h2 className="text-sm font-semibold">GitHub repositories</h2>
      <p className="text-xs text-muted">
        Select repos the assistant may read issues from and create issues in via workflows.
      </p>
      {granted.data?.items?.length ? (
        <p className="text-xs text-muted">
          Granted: {granted.data.items.map(r => `${r.owner}/${r.repo}`).join(", ")}
        </p>
      ) : (
        <p className="text-xs text-muted">No repos selected yet. Connect GitHub first.</p>
      )}
      <div className="flex gap-2">
        <input
          className="flex-1 h-9 rounded-md bg-surface-canvas border border-border px-2 text-sm"
          placeholder="Search your repos…"
          value={query}
          onChange={e => setQuery(e.target.value)}
        />
        <button
          type="button"
          className="btn-primary text-xs"
          disabled={save.isPending || Object.keys(selected).length === 0}
          onClick={() => void saveSelection()}
        >
          Save selection
        </button>
      </div>
      {browse.isFetching && <p className="text-xs text-muted">Searching…</p>}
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