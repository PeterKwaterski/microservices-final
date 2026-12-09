import { expect, test } from "@playwright/test";
import { apiGet } from "./helpers/api";

test.describe("@authenticated gateway APIs via /api proxy", () => {
  test("GET /accounts", async ({ request }) => {
    const res = await apiGet(request, "/accounts");
    expect(res.status()).toBe(200);
    const body = (await res.json()) as { items?: unknown[] };
    expect(Array.isArray(body.items)).toBeTruthy();
  });

  test("GET /workflows", async ({ request }) => {
    const res = await apiGet(request, "/workflows");
    expect(res.status()).toBe(200);
    const body = (await res.json()) as { items?: unknown[]; workflows?: unknown[] };
    const list = body.items ?? body.workflows;
    expect(list === undefined || Array.isArray(list)).toBeTruthy();
  });

  test("GET /briefing/latest", async ({ request }) => {
    const res = await apiGet(request, "/briefing/latest");
    expect([200, 404]).toContain(res.status());
  });

  test("GET /memory/facts", async ({ request }) => {
    const res = await apiGet(request, "/memory/facts?page=1&page_size=10");
    expect(res.status()).toBe(200);
    const body = (await res.json()) as { items?: unknown[]; facts?: unknown[] };
    const list = body.items ?? body.facts;
    expect(list === undefined || Array.isArray(list)).toBeTruthy();
  });

  test("GET /integrations/mcp/catalog", async ({ request }) => {
    const res = await apiGet(request, "/integrations/mcp/catalog");
    expect(res.status()).toBe(200);
  });

  test("GET /emails list", async ({ request }) => {
    const res = await apiGet(request, "/emails/?page=1&page_size=5");
    expect(res.status()).toBe(200);
    const body = (await res.json()) as { items?: unknown[] };
    expect(Array.isArray(body.items)).toBeTruthy();
  });
});

test.describe("@authenticated navigation", () => {
  test("authenticated shell routes load", async ({ page }) => {
    await page.goto("/workflows");
    await expect(page.getByRole("heading", { name: /workflows & skills/i })).toBeVisible({
      timeout: 60_000,
    });

    await page.goto("/memory");
    await expect(page.getByRole("heading", { name: /^memory$/i })).toBeVisible({ timeout: 60_000 });

    await page.goto("/briefing");
    await expect(page.getByRole("heading", { name: /daily briefing/i })).toBeVisible({
      timeout: 60_000,
    });
  });
});
