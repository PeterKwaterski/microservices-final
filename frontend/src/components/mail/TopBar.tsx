import { useAccounts } from "../../hooks/useAccounts";

type TopBarProps = {
  search: string;
  onSearchChange: (value: string) => void;
  mailbox: string;
  onMailboxChange: (mailbox: string) => void;
};

export function TopBar({ search, onSearchChange, mailbox, onMailboxChange }: TopBarProps) {
  const accounts = useAccounts();

  return (
    <div className="flex items-center gap-4 h-10 px-4 border-b border-border bg-surface-canvas shrink-0">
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
    </div>
  );
}
