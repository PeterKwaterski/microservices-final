declare global {
  interface Window {
    __ENV__?: Record<string, string>;
  }
}

function readEnv(key: string, fallback = ""): string {
  if (typeof window !== "undefined" && window.__ENV__?.[key]) {
    return window.__ENV__[key]!;
  }
  const fromProcess =
    typeof process !== "undefined" && process.env?.[key] ? process.env[key] : undefined;
  if (fromProcess) return fromProcess;
  return fallback;
}

export const API_BASE = readEnv("PUBLIC_API_BASE", "/api");
export const AUTH0_DOMAIN = readEnv("PUBLIC_AUTH0_DOMAIN");
export const AUTH0_CLIENT_ID = readEnv("PUBLIC_AUTH0_CLIENT_ID");
export const AUTH0_AUDIENCE = readEnv("PUBLIC_AUTH0_AUDIENCE");

export function authConfigured(): boolean {
  return Boolean(AUTH0_DOMAIN && AUTH0_CLIENT_ID && AUTH0_AUDIENCE);
}
