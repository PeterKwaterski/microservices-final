import { expect, test } from "@playwright/test";

test.describe("@smoke public health", () => {
  test("gateway email health via UI proxy path shape", async ({ request }) => {
    const gateway = await request.get("http://localhost:8080/emails/health");
    expect(gateway.ok()).toBeTruthy();
    const body = (await gateway.json()) as { status: string };
    expect(body).toMatchObject({ status: "healthy" });
  });

  test("frontend serves the app shell", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /mail|configuration required/i })).toBeVisible();
  });
});

test.describe("@smoke cron", () => {
  test("cron workflows run accepts CRON_SECRET", async ({ request }) => {
    const secret = process.env.CRON_SECRET ?? "dev-cron-secret";
    const res = await request.post("http://localhost:8080/cron/workflows/run", {
      headers: { Authorization: `Bearer ${secret}` },
    });
    expect([200, 204]).toContain(res.status());
  });
});
