/** Human wording for internal enum values, so raw identifiers never reach the UI. */

export const TRIGGER_LABELS: Record<string, string> = {
  email_ingest: "When an email arrives",
  teams_ingest: "When a Teams message arrives",
  github_ingest: "When a GitHub issue changes",
  schedule: "On a schedule",
  manual: "Only when run manually",
};

export const CATEGORY_LABELS: Record<string, string> = {
  needs_attention: "Needs attention",
  draft_ready: "Draft ready",
  junk: "Junk",
};

export const CAPABILITY_LABELS: Record<string, string> = {
  mail: "Mail",
  teams_chat: "Teams",
  github_api: "Issues",
};

export function label(map: Record<string, string>, value: string | null | undefined): string {
  if (!value) return "";
  return map[value] ?? value.replace(/_/g, " ");
}
