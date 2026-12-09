const STORAGE_KEY = "agent_backfill_max_messages";
export const DEFAULT_BACKFILL_MAX_MESSAGES = 25;
export const MIN_BACKFILL_MAX_MESSAGES = 1;
export const MAX_BACKFILL_MAX_MESSAGES = 500;

export function readBackfillMaxMessages(): number {
  if (typeof window === "undefined") return DEFAULT_BACKFILL_MAX_MESSAGES;
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) return DEFAULT_BACKFILL_MAX_MESSAGES;
  const parsed = Number(raw);
  if (!Number.isFinite(parsed)) return DEFAULT_BACKFILL_MAX_MESSAGES;
  return clampBackfillMaxMessages(Math.trunc(parsed));
}

export function saveBackfillMaxMessages(value: number): number {
  const clamped = clampBackfillMaxMessages(value);
  if (typeof window !== "undefined") {
    window.localStorage.setItem(STORAGE_KEY, String(clamped));
  }
  return clamped;
}

export function clampBackfillMaxMessages(value: number): number {
  return Math.min(MAX_BACKFILL_MAX_MESSAGES, Math.max(MIN_BACKFILL_MAX_MESSAGES, value));
}