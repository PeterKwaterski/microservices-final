import { expect, test } from "@playwright/test";
import { apiGet, apiPost } from "./helpers/api";

test.describe("@slow agent and mail paths", () => {
  test.beforeAll(() => {
    if (!process.env.OPENAI_API_KEY) {
      test.skip(true, "OPENAI_API_KEY not set in environment");
    }
  });

  test("workflows page shows system workflows", async ({ page }) => {
    await page.goto("/workflows");
    await expect(page.getByRole("heading", { name: /workflows & skills/i })).toBeVisible({
      timeout: 60_000,
    });
    await expect(page.locator("body")).toContainText(/classify|workflow|skill/i, { timeout: 30_000 });
  });

  test("mail review folder request", async ({ request }) => {
    const res = await apiGet(request, "/emails/?page=1&page_size=10&folder_semantic=review");
    expect(res.status()).toBe(200);
    const body = (await res.json()) as { items: unknown[] };
    expect(Array.isArray(body.items)).toBeTruthy();
  });

  test("compile workflow when a workflow id exists", async ({ request }) => {
    const listRes = await apiGet(request, "/workflows");
    expect(listRes.ok()).toBeTruthy();
    const listBody = (await listRes.json()) as {
      items?: { id?: string; workflow_id?: string }[];
      workflows?: { id?: string; workflow_id?: string }[];
    };
    const workflows = listBody.items ?? listBody.workflows ?? [];
    if (workflows.length === 0) {
      test.skip(true, "No workflows to compile");
    }
    const id = workflows[0].workflow_id ?? workflows[0].id;
    if (!id) {
      test.skip(true, "Workflow missing id");
    }
    const compileRes = await apiPost(request, `/workflows/${id}/compile`, {});
    expect([200, 202, 204]).toContain(compileRes.status());
  });
});
