export type ProviderName = "google" | "microsoft" | "github";
export type ConnectionStatus = "active" | "revoked" | "error";

export type ConnectionSummary = {
  mailbox_email: string;
  provider: ProviderName;
  status: ConnectionStatus;
  capabilities?: string[];
  provider_account_id?: string | null;
  backfill_completed_at?: string | null;
  backfill_error?: string | null;
  backfill_max_messages?: number | null;
  backfill_imported_count?: number;
  backfill_target_count?: number | null;
};

export type ConnectionListResponse = {
  items: ConnectionSummary[];
};
