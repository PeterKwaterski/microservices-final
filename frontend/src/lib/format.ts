export function formatMessageTime(iso: string): string {
  const date = new Date(iso);
  const now = new Date();
  const sameDay =
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate();
  if (sameDay) {
    return date.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
  }
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function displayFrom(from: string): string {
  const match = from.match(/^([^<]+)</);
  if (match?.[1]) return match[1].trim().replace(/^"|"$/g, "");
  return from;
}
/** Decode HTML entities (e.g. Gmail snippets like "I&#39;m") without rendering markup. */
export function decodeEntities(text: string | null | undefined): string {
  if (!text) return "";
  if (!text.includes("&")) return text;
  const el = document.createElement("textarea");
  el.innerHTML = text;
  return el.value;
}
