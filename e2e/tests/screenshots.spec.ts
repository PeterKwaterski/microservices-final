import path from "node:path";
import { expect, test } from "@playwright/test";

/**
 * Captures app screenshots for docs/presentation. Opt-in:
 *   CAPTURE_SCREENSHOTS=1 npx playwright test tests/screenshots.spec.ts --project=chromium
 */
const outDir = path.join(__dirname, "..", "..", "docs", "screenshots");
const enabled = process.env.CAPTURE_SCREENSHOTS === "1";

test.describe("screenshots", () => {
  test.skip(!enabled, "set CAPTURE_SCREENSHOTS=1 to capture");
  test.use({ viewport: { width: 1600, height: 900 } });

  const pages: Array<[string, string]> = [
    ["briefing", "/briefing"],
    ["workflows", "/workflows"],
    ["memory", "/memory"],
    ["accounts", "/settings/accounts"],
    ["teams", "/teams"],
  ];

  for (const [name, route] of pages) {
    test(`page ${name}`, async ({ page }) => {
      await page.goto(route);
      await page.waitForLoadState("networkidle");
      await page.waitForTimeout(2_000);
      await page.screenshot({ path: path.join(outDir, `${name}.png`) });
    });
  }

  test("mail with generated reply", async ({ page }) => {
    await page.goto("/mail");
    await page.getByRole("button", { name: /^All mail/ }).click();
    const first = page.locator("button", { has: page.locator("p.text-xs.text-muted") }).first();
    await expect(first).toBeVisible({ timeout: 60_000 });
    await page.screenshot({ path: path.join(outDir, "mail.png") });
    await first.click();
    await page.getByRole("button", { name: /draft reply/i }).click();
    await expect(page.getByPlaceholder("Subject")).toHaveValue(/^re:/i, { timeout: 120_000 });
    await page.waitForTimeout(1_000);
    await page.screenshot({ path: path.join(outDir, "mail-reply.png") });
  });

  test("jaeger traces", async ({ page }) => {
    await page.goto("http://localhost:16686/search?service=api-gateway&limit=20&lookback=1h");
    await expect(page.getByText(/\d+ Traces?/).first()).toBeVisible({ timeout: 60_000 });
    await page.waitForTimeout(1_000);
    await page.screenshot({ path: path.join(outDir, "jaeger.png") });
  });
});
