import { expect, test } from "@playwright/test";

test.describe("@manual connect accounts", () => {
  test("settings accounts — manual OAuth takeover", async ({ page }) => {
    test.slow();
    await page.goto("/settings/accounts");
    await expect(page.getByRole("heading", { name: /connected accounts/i })).toBeVisible();

    await expect(page.getByRole("button", { name: /connect microsoft/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /connect google/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /connect github/i })).toBeVisible();

    if (process.env.E2E_MANUAL_CONNECT === "1") {
      await test.step("Complete provider OAuth in the browser, then resume", async () => {
        await page.pause();
      });
    }

    await expect(page.getByText(/no mailboxes connected yet|sync ready|backfill/i)).toBeVisible();
  });
});
