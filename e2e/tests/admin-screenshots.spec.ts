import path from "node:path";
import { expect, test } from "@playwright/test";

/**
 * Captures the operator/admin views (Grafana dashboards, Prometheus targets) for the docs and
 * presentation. Opt-in (the admin page test also needs E2E_BASE_URL and an admin e2e login); point it at port-forwards of the cluster's services, e.g.
 *   kubectl -n workplace-assistant port-forward svc/grafana 3301:3000
 *   kubectl -n workplace-assistant port-forward svc/prometheus 9091:9090
 *   CAPTURE_ADMIN_SCREENSHOTS=1 GRAFANA_URL=http://localhost:3301 PROMETHEUS_URL=http://localhost:9091 \
 *     GRAFANA_USER=admin GRAFANA_PASSWORD=... npx playwright test tests/admin-screenshots.spec.ts --project=chromium --no-deps
 */
const outDir = path.join(__dirname, "..", "..", "docs", "screenshots");
const enabled = process.env.CAPTURE_ADMIN_SCREENSHOTS === "1";
const grafana = process.env.GRAFANA_URL ?? "http://localhost:3001";
const prometheus = process.env.PROMETHEUS_URL ?? "http://localhost:9090";
const range = process.env.GRAFANA_RANGE ?? "from=now-6h&to=now";

test.describe("admin screenshots", () => {
  test.skip(!enabled, "set CAPTURE_ADMIN_SCREENSHOTS=1 to capture");
  test.use({ viewport: { width: 1600, height: 900 } });

  test("admin statistics page", async ({ page }) => {
    // Uses the logged-in e2e account (needs the admin:statistics permission) and E2E_BASE_URL.
    await page.goto("/admin");
    await page.getByRole("button", { name: "1h" }).click();
    await expect(page.locator("table tbody tr").first()).toBeVisible({ timeout: 60_000 });
    await page.waitForTimeout(1_500);
    await page.screenshot({ path: path.join(outDir, "admin-statistics.png") });
  });

  test("grafana dashboards", async ({ page }) => {
    await page.goto(`${grafana}/login`);
    await page.getByPlaceholder(/email or username/i).fill(process.env.GRAFANA_USER ?? "admin");
    await page.getByPlaceholder(/password/i).fill(process.env.GRAFANA_PASSWORD ?? "admin");
    await page.getByRole("button", { name: /log in/i }).click();
    await expect(page).not.toHaveURL(/\/login/, { timeout: 30_000 });

    for (const [uid, file] of [
      ["ms-gateway-overview", "grafana-gateway.png"],
      ["ms-per-service-http", "grafana-services.png"],
    ] as const) {
      await page.goto(`${grafana}/d/${uid}?orgId=1&${range}&kiosk`);
      await page.waitForLoadState("networkidle");
      await page.waitForTimeout(4_000); // let panels finish rendering
      await page.screenshot({ path: path.join(outDir, file) });
    }
  });

  test("prometheus targets", async ({ page }) => {
    await page.goto(`${prometheus}/targets`);
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(3_000);
    await page.screenshot({ path: path.join(outDir, "prometheus-targets.png") });
  });
});
