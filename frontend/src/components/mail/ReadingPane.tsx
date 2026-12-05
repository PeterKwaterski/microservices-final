import { DraftComposer } from "./DraftComposer";
import { ThreadMessage } from "./ThreadMessage";
import { useThread } from "../../hooks/useThread";

type ReadingPaneProps = {
  emailId: string | null;
  reviewContext?: boolean;
};

export function ReadingPane({ emailId, reviewContext = false }: ReadingPaneProps) {
  const { data, isLoading, error } = useThread(emailId);
  const threadId = data?.thread_id ?? data?.messages[0]?.summary.thread_id ?? null;
  const defaultMailbox =
    data?.mailbox_email ?? data?.messages.at(-1)?.summary.connection_mailbox_email ?? null;

  if (!emailId) {
    return (
      <div className="flex-1 flex items-center justify-center text-muted text-sm bg-surface-canvas">
        Select a message to read
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col min-w-0 bg-surface-canvas">
      <div className="flex-1 overflow-y-auto p-4">
        {isLoading && <p className="text-sm text-muted">Loading conversation…</p>}
        {error && (
          <p className="text-sm text-red-400">{error instanceof Error ? error.message : "Failed to load"}</p>
        )}
        {data?.messages.map(msg => (
          <ThreadMessage key={msg.summary.email_id} message={msg} />
        ))}
      </div>
      <DraftComposer
        threadId={threadId}
        reviewContext={reviewContext}
        defaultMailbox={defaultMailbox}
      />
    </div>
  );
}