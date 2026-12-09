export type EmailSummary = {
  email_id: string;
  thread_id: string;
  subject: string;
  from_address: string;
  to: string;
  snippet: string;
  received_at: string;
  read: boolean;
  connection_mailbox_email?: string | null;
  /** What the agent decided; null/undefined = not classified yet. */
  agent_category?: "junk" | "needs_attention" | "draft_ready" | null;
};

export type EmailDetail = {
  summary: EmailSummary;
  cc: string;
  bcc: string;
  body_text: string;
  body_html: string;
  attachments: unknown[];
};

export type EmailListResponse = {
  items: EmailSummary[];
  total: number;
  page: number;
  page_size: number;
};

export type ThreadResponse = {
  thread_id: string;
  messages: EmailDetail[];
  mailbox_email?: string | null;
};

export type GeneratedDraftContent = {
  to: string;
  cc?: string | null;
  bcc?: string | null;
  subject: string;
  body_text: string;
  body_html?: string | null;
  reply_id: string;
};

export type DraftResponse = {
  draft_id: string;
  status: "created" | "updated";
};

export type DraftDetailResponse = {
  draft_id: string;
  thread_id: string;
  send_status: "idle" | "queued" | "sent" | "failed";
  content: GeneratedDraftContent;
};

export type DraftSendOverrides = {
  to?: string;
  cc?: string;
  bcc?: string;
  subject?: string;
  body_text?: string;
  body_html?: string;
  mailbox_email?: string;
};

export type SendDraftResponse = {
  draft_id: string;
  message_id: string | null;
  status: "queued" | "sent";
};

export type DraftSendStatusResponse = {
  draft_id: string;
  send_status: "idle" | "queued" | "sent" | "failed";
  send_error?: string | null;
  sent_provider_message_id?: string | null;
};
