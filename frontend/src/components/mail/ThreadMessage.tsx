import type { EmailDetail } from "../../types/email";
import { displayFrom, formatMessageTime } from "../../lib/format";

export function ThreadMessage({ message }: { message: EmailDetail }) {
  const { summary } = message;
  const hasHtml = Boolean(message.body_html?.trim());

  return (
    <article className="border border-border rounded-lg overflow-hidden bg-surface-elevated mb-4">
      <header className="px-4 py-3 border-b border-border space-y-1">
        <h3 className="text-base font-semibold text-white">{summary.subject || "(No subject)"}</h3>
        <div className="text-xs text-muted flex flex-wrap gap-x-3 gap-y-1">
          <span>
            <span className="text-white/50">From </span>
            {displayFrom(summary.from_address)}
          </span>
          <span>
            <span className="text-white/50">To </span>
            {summary.to}
          </span>
          <span>{formatMessageTime(summary.received_at)}</span>
        </div>
      </header>
      <div className="p-4 text-sm text-white/90 leading-relaxed">
        {hasHtml ? (
          <iframe
            title="Message body"
            sandbox=""
            srcDoc={message.body_html}
            className="w-full min-h-[120px] border-0 bg-white text-black rounded"
          />
        ) : (
          <pre className="whitespace-pre-wrap font-sans">{message.body_text}</pre>
        )}
      </div>
    </article>
  );
}
