import { useAuth0 } from "@auth0/auth0-react";
import { Link } from "react-router-dom";
import { useAccounts } from "../../hooks/useAccounts";

type TopBarProps = {
  search: string;
  onSearchChange: (value: string) => void;
  mailbox: string;
  onMailboxChange: (mailbox: string) => void;
};

export function TopBar({ search, onSearchChange, mailbox, onMailboxChange }: TopBarProps) {
  const { user, logout } = useAuth0();
  const accounts = useAccounts();

  return (
    <header className="flex items-center gap-4 h-12 px-4 border-b border-border bg-surface-canvas shrink-0">
      <span className="text-sm font-semibold tracking-wide text-white">Mail</span>
      {accounts.data && accounts.data.items.length > 0 && (
        <select
          className="h-8 rounded-md bg-surface-elevated border border-border text-xs text-white px-2 max-w-[200px]"
          value={mailbox}
          onChange={e => onMailboxChange(e.target.value)}
          aria-label="Filter by mailbox"
        >
          <option value="">All mailboxes</option>
          {accounts.data.items.map(a => (
            <option key={a.mailbox_email} value={a.mailbox_email}>
              {a.mailbox_email}
            </option>
          ))}
        </select>
      )}
      <div className="flex-1 max-w-xl">
        <input
          type="search"
          placeholder="Search mail"
          value={search}
          onChange={e => onSearchChange(e.target.value)}
          className="w-full h-8 px-3 rounded-md bg-surface-elevated border border-border text-sm text-white placeholder:text-muted focus:outline-none focus:border-white/40"
        />
      </div>
      <Link to="/settings/accounts" className="text-xs text-muted hover:text-white transition-colors">
        Accounts
      </Link>
      <span className="text-xs text-muted truncate max-w-[140px]" title={user?.email}>
        {user?.email}
      </span>
      <button type="button" className="btn-ghost text-xs py-1 px-2" onClick={() => logout({ logoutParams: { returnTo: window.location.origin } })}>
        Sign out
      </button>
    </header>
  );
}