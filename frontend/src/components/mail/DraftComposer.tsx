import { useEffect, useState } from "react";
import type { DraftSendOverrides } from "../../types/email";
import { useAccounts } from "../../hooks/useAccounts";
import {
  useCreateDraft,
  useDraft,
  useDraftByThread,
  useDraftSendStatus,
  useSendDraft,
} from "../../hooks/useDraft";

type DraftComposerProps = {
  threadId: string | null;
  reviewContext?: boolean;
  defaultMailbox?: string | null;
};

export function DraftComposer({
  threadId,
  reviewContext = false,
  defaultMailbox = null,
}: DraftComposerProps) {
  const accounts = useAccounts();
  const createDraft = useCreateDraft();
  const sendDraft = useSendDraft();
  const threadDraft = useDraftByThread(threadId);
  const [draftId, setDraftId] = useState<string | null>(null);
  const [autoLoaded, setAutoLoaded] = useState(false);
  const [pollStatus, setPollStatus] = useState(false);
  const draftQuery = useDraft(draftId);
  const statusQuery = useDraftSendStatus(draftId, pollStatus);

  const [to, setTo] = useState("");
  const [cc, setCc] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [banner, setBanner] = useState<string | null>(null);
  const [sendMailbox, setSendMailbox] = useState("");

  const activeMailboxes = accounts.data?.items.map(a => a.mailbox_email) ?? [];
  const showMailboxPicker = activeMailboxes.length > 1;

  useEffect(() => {
    setDraftId(null);
    setAutoLoaded(false);
    setBanner(null);
    setPollStatus(false);
    if (defaultMailbox) setSendMailbox(defaultMailbox);
    else if (activeMailboxes.length === 1) setSendMailbox(activeMailboxes[0] ?? "");
    else setSendMailbox("");
  }, [threadId, defaultMailbox, activeMailboxes]);

  useEffect(() => {
    if (!defaultMailbox && activeMailboxes.length === 1) {
      setSendMailbox(activeMailboxes[0] ?? "");
    }
  }, [defaultMailbox, activeMailboxes]);

  useEffect(() => {
    if (!threadId || createDraft.isPending) return;
    if (threadDraft.data) {
      setDraftId(threadDraft.data.draft_id);
      setAutoLoaded(true);
    }
  }, [threadId, threadDraft.data, createDraft.isPending]);

  useEffect(() => {
    if (!draftQuery.data) return;
    const { content } = draftQuery.data;
    setTo(content.to);
    setCc(content.cc ?? "");
    setSubject(content.subject);
    setBody(content.body_text);
  }, [draftQuery.data]);

  useEffect(() => {
    const status = statusQuery.data?.send_status;
    if (status === "sent") {
      setBanner("Message sent.");
      setPollStatus(false);
    } else if (status === "failed") {
      setBanner(statusQuery.data?.send_error ?? "Send failed.");
      setPollStatus(false);
    }
  }, [statusQuery.data]);

  async function handleGenerate() {
    if (!threadId) return;
    setBanner(null);
    setAutoLoaded(false);
    setDraftId(null);
    try {
      const result = await createDraft.mutateAsync(threadId);
      setDraftId(result.draft_id);
    } catch (e) {
      setBanner(e instanceof Error ? e.message : "Failed to generate draft");
    }
  }

  function buildOverrides(): DraftSendOverrides | undefined {
    const base = draftQuery.data?.content;
    if (!base) return undefined;
    const overrides: DraftSendOverrides = {};
    if (to !== base.to) overrides.to = to;
    if (cc !== (base.cc ?? "")) overrides.cc = cc;
    if (subject !== base.subject) overrides.subject = subject;
    if (body !== base.body_text) overrides.body_text = body;
    if (showMailboxPicker && sendMailbox) overrides.mailbox_email = sendMailbox;
    return Object.keys(overrides).length ? overrides : undefined;
  }

  async function handleSend() {
    if (!draftId) return;
    setBanner(null);
    try {
      await sendDraft.mutateAsync({ draftId, overrides: buildOverrides() });
      setPollStatus(true);
      setBanner("Send queued…");
    } catch (e) {
      setBanner(e instanceof Error ? e.message : "Failed to send");
    }
  }

  const generating = createDraft.isPending;
  const sending = sendDraft.isPending || pollStatus;

  return (
    <section className="border-t border-border bg-[#1e1e1e] p-4 shrink-0">
      <div className="flex items-center justify-between mb-3">
        <h4 className="text-sm font-semibold text-white">Reply assistant</h4>
        <div className="flex gap-2">
          <button
            type="button"
            className="btn-primary text-xs"
            disabled={!threadId || generating}
            onClick={handleGenerate}
          >
            {generating ? "Generating…" : "Generate reply"}
          </button>
          <button
            type="button"
            className="btn-ghost text-xs"
            disabled={!draftId || sending}
            onClick={handleSend}
          >
            {sending ? "Sending…" : "Send"}
          </button>
        </div>
      </div>
      {banner && <p className="text-xs mb-2 text-white/70">{banner}</p>}
      {autoLoaded && draftId && reviewContext && (
        <p className="text-xs mb-2 text-emerald-400/90">AI draft ready — review and send.</p>
      )}
      {draftId && (
        <div className="space-y-2 text-sm">
          {showMailboxPicker && (
            <label className="block text-xs text-muted">
              Send from
              <select
                className="field mt-1"
                value={sendMailbox}
                onChange={e => setSendMailbox(e.target.value)}
              >
                <option value="">Select mailbox…</option>
                {activeMailboxes.map(m => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </label>
          )}
          <input
            className="field"
            value={to}
            onChange={e => setTo(e.target.value)}
            placeholder="To"
          />
          <input
            className="field"
            value={cc}
            onChange={e => setCc(e.target.value)}
            placeholder="Cc"
          />
          <input
            className="field"
            value={subject}
            onChange={e => setSubject(e.target.value)}
            placeholder="Subject"
          />
          <textarea
            className="field min-h-[100px] resize-y"
            value={body}
            onChange={e => setBody(e.target.value)}
            placeholder="Draft body"
          />
        </div>
      )}
      {!draftId && (
        <p className="text-xs text-muted">Generate an AI draft for this conversation, edit it, then send.</p>
      )}
    </section>
  );
}