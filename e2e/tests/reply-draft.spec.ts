import { expect, test } from "@playwright/test";

/**
 * Regression test for the reply assistant: a generated draft must stay visible in the
 * composer (it used to be wiped immediately by a reset effect that re-ran on every render).
 * Calls the real LLM, so it is tagged @slow and needs at least one synced email.
 */
test.describe("@slow reply assistant", () => {
  test("Generate reply fills the composer and keeps the draft", async ({ page }) => {
    await page.goto("/mail");
    await page.getByRole("button", { name: /^All mail/ }).click();

    const firstMessage = page.locator("button", { has: page.locator("p.text-xs.text-muted") }).first();
    await expect(firstMessage).toBeVisible({ timeout: 60_000 });
    await firstMessage.click();

    const generate = page.getByRole("button", { name: /draft reply/i });
    await expect(generate).toBeEnabled({ timeout: 30_000 });
    await generate.click();

    const subject = page.getByPlaceholder("Subject");
    const body = page.getByPlaceholder("Draft body");
    await expect(subject).toHaveValue(/^re:/i, { timeout: 120_000 });
    await expect(body).not.toHaveValue("");
    await expect(body).not.toHaveValue(/\[your name\]/i);

    // The draft must survive further renders (e.g. background refetches).
    await page.waitForTimeout(3_000);
    await expect(body).toBeVisible();
    await expect(page.getByRole("button", { name: /^send$/i })).toBeEnabled();
  });
});
