import fs from "node:fs";
import path from "node:path";
import type { APIRequestContext } from "@playwright/test";

const tokenFile = path.join(__dirname, "..", "..", ".auth", "token.json");

export function loadAccessToken(): string {
  const raw = fs.readFileSync(tokenFile, "utf8");
  const parsed = JSON.parse(raw) as { access_token: string };
  if (!parsed.access_token) {
    throw new Error("token.json missing access_token — re-run auth setup");
  }
  return parsed.access_token;
}

export async function apiGet(request: APIRequestContext, apiPath: string) {
  const base = process.env.E2E_BASE_URL ?? "http://localhost:3000";
  const token = loadAccessToken();
  return request.get(`${base}/api${apiPath}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
}

export async function apiPost(request: APIRequestContext, apiPath: string, body?: unknown) {
  const base = process.env.E2E_BASE_URL ?? "http://localhost:3000";
  const token = loadAccessToken();
  return request.post(`${base}/api${apiPath}`, {
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    data: body,
  });
}
