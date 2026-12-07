export type ProviderName = "google" | "microsoft" | "github";
export type ConnectionStatus = "active" | "revoked" | "error";
export type BackfillStatus = "started" | "completed" | "error";

export type ConnectionSummary = {
  mailbox_email: string;
  provider: ProviderName;
  status: ConnectionStatus;
  capabilities?: string[];
  provider_account_id?: string | null;
  backfill_completed_at?: string | null;
  backfill_error?: string | null;
};

export type ConnectionListResponse = {
  items: ConnectionSummary[];
};