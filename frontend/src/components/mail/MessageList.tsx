import type { EmailSummary } from "../../types/email";
import { decodeEntities, displayFrom, formatMessageTime } from "../../lib/format";
import { CATEGORY_LABELS, label } from "../../lib/labels";

type MessageListProps = {
  items: EmailSummary[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  total: number;
  page: number;
  pageSize: number;
  onPageChange: (page: number) => void;
  isLoading: boolean;
  /** Category the current folder already implies (e.g. "junk" in Junk); its badge is redundant there. */
  folderCategory?: string | null;
  /** Shown in the Junk folder: moves everything in it to Trash. */
  onEmptyFolder?: () => void;
  emptyingFolder?: boolean;
  error: string | null;
};

export function MessageList({
  items,
  selectedId,
  onSelect,
  total,
  page,
  pageSize,
  onPageChange,
  isLoading,
  error,
  folderCategory,
  onEmptyFolder,
  emptyingFolder = false,
}: MessageListProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <section className="flex flex-col h-full border-r border-border bg-surface-panel w-[380px] shrink-0">
      <div className="flex items-center justify-between px-3 h-10 border-b border-border text-xs text-muted">
        <span>{total} message{total === 1 ? "" : "s"}</span>
        <div className="flex gap-1 items-center">
          {onEmptyFolder && total > 0 && (
            <button
              type="button"
              className="btn-ghost py-0.5 px-2 mr-2 disabled:opacity-40"
              disabled={emptyingFolder}
              onClick={onEmptyFolder}
            >
              {emptyingFolder ? "Emptying…" : "Empty junk"}
            </button>
          )}
          <button
            type="button"
            className="btn-ghost py-0.5 px-2 disabled:opacity-40"
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
          >
            Prev
          </button>
          <span>
            {page} / {totalPages}
          </span>
          <button
            type="button"
            className="btn-ghost py-0.5 px-2 disabled:opacity-40"
            disabled={page >= totalPages}
            onClick={() => onPageChange(page + 1)}
          >
            Next
          </button>
        </div>
      </div>
      <div className="flex-1 overflow-y-auto">
        {isLoading && <p className="p-4 text-sm text-muted">Loading…</p>}
        {error && <p className="p-4 text-sm text-red-400">{error}</p>}
        {!isLoading && !error && items.length === 0 && (
          <p className="p-4 text-sm text-muted">No messages in this folder.</p>
        )}
        {items.map(item => {
          const selected = item.email_id === selectedId;
          return (
            <button
              key={item.email_id}
              type="button"
              onClick={() => onSelect(item.email_id)}
              className={`w-full text-left px-3 py-2.5 border-b border-border/60 transition-colors border-l-2 ${
                selected ? "border-l-white bg-surface-row-hover" : "border-l-transparent hover:bg-surface-row-hover"
              }`}
            >
              <div className="flex justify-between gap-2 mb-0.5">
                <span className={`text-sm truncate ${item.read ? "text-white/80" : "text-white font-semibold"}`}>
                  {displayFrom(item.from_address)}
                </span>
                <span className="text-[11px] text-muted shrink-0">{formatMessageTime(item.received_at)}</span>
              </div>
              <p className={`text-sm truncate ${item.read ? "text-white/70" : "text-white"}`}>{item.subject || "(No subject)"}</p>
              <p className="text-xs text-muted truncate mt-0.5">{decodeEntities(item.snippet)}</p>
              <div className="flex items-center gap-2 mt-0.5 min-w-0">
                {item.agent_category && item.agent_category !== folderCategory && (
                  <CategoryBadge category={item.agent_category} />
                )}
                {item.connection_mailbox_email && (
                  <p className="text-[10px] text-muted/80 truncate">{item.connection_mailbox_email}</p>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}

/** The assistant's decision for a message (only shown when the folder doesn't already say it). */
function CategoryBadge({ category }: { category: NonNullable<EmailSummary["agent_category"]> }) {
  return (
    <span className="text-[10px] shrink-0 rounded px-1.5 py-px border border-white/30 text-white/85">
      {label(CATEGORY_LABELS, category)}
    </span>
  );
}
