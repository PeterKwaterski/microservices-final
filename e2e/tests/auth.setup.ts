import fs from "node:fs";
import path from "node:path";
import { expect, test as setup } from "@playwright/test";

const authDir = path.join(__dirname, "..", ".auth");
const authFile = path.join(authDir, "user.json");
const tokenFile = path.join(authDir, "token.json");

function requireEnv(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Missing ${name} — set in e2e/.env or repo root .env (see e2e/.env.example)`);
  }
  return value;
}

async function assertAuth0ReadyForLogin(page: import("@playwright/test").Page) {
  const appAuthError = page.getByText(/^Auth error:/);
  if (await appAuthError.isVisible().catch(() => false)) {
    const details = (await appAuthError.innerText()).replace(/\s+/g, " ").trim();
    if (/not authorized to access resource server/i.test(details)) {
      throw new Error(
        `${details} — In Auth0 Dashboard → APIs → (identifier = PUBLIC_AUTH0_AUDIENCE / AUTH0_API_AUDIENCE) → ` +
          `Application Access, enable your SPA (PUBLIC_AUTH0_CLIENT_ID). Gateway and frontend audience values must match.`,
      );
    }
    throw new Error(`${details} — fix Auth0 / .env before retrying e2e setup.`);
  }

  const callbackMismatch = page.getByText(/callback url mismatch/i);
  if (await callbackMismatch.isVisible().catch(() => false)) {
    const origin = new URL(process.env.E2E_BASE_URL ?? "http://localhost:3000").origin;
    throw new Error(
      `Auth0 rejected the login: callback URL mismatch. In Auth0 Dashboard → Applications → your SPA ` +
        `(PUBLIC_AUTH0_CLIENT_ID), add ${origin} to Allowed Callback URLs, Allowed Logout URLs, and Allowed Web Origins.`,
    );
  }
  const auth0Error = page.getByText(/oops!, something went wrong/i);
  if (await auth0Error.isVisible().catch(() => false)) {
    const details = (await page.locator("body").innerText().catch(() => "")).replace(/\s+/g, " ").trim();
    throw new Error(`Auth0 showed an error instead of the login form: ${details.slice(0, 400)}`);
  }
}

async function auth0Login(page: import("@playwright/test").Page, email: string, password: string) {
  await page.goto("/");
  await page.getByRole("button", { name: "Sign in" }).click();

  await page.waitForURL(/auth0\.com|\/authorize/, { timeout: 60_000 });

  const username = page.locator('input[name="username"], input[type="email"]#username, input[id="username"]');
  const loginDeadline = Date.now() + 30_000;
  while (Date.now() < loginDeadline) {
    await assertAuth0ReadyForLogin(page);
    if (await username.first().isVisible()) {
      break;
    }
    await page.waitForTimeout(500);
  }
  if (!(await username.first().isVisible())) {
    await assertAuth0ReadyForLogin(page);
    throw new Error(`Auth0 login form not visible (URL: ${page.url()})`);
  }
  await username.first().fill(email);

  const passwordInput = page.locator('input[name="password"], input[type="password"]');
  // Identifier-first vs single-screen Universal Login
  if (!(await passwordInput.first().isVisible().catch(() => false))) {
    const emailContinue = page.getByRole("button", { name: "Continue", exact: true });
    if (await emailContinue.isVisible().catch(() => false)) {
      await emailContinue.click();
    } else {
      const nextBtn = page.getByRole("button", { name: "Next", exact: true });
      if (await nextBtn.isVisible().catch(() => false)) {
        await nextBtn.click();
      }
    }
  }

  await passwordInput.first().waitFor({ state: "visible", timeout: 30_000 });
  await passwordInput.first().fill(password);
  const logInBtn = page.getByRole("button", { name: "Log in", exact: true });
  if (await logInBtn.isVisible().catch(() => false)) {
    await logInBtn.click();
  } else {
    await page.getByRole("button", { name: "Continue", exact: true }).click();
  }

  const appOrigin = new URL(process.env.E2E_BASE_URL ?? "http://localhost:3000").origin;
  const redirectDeadline = Date.now() + 120_000;
  while (Date.now() < redirectDeadline) {
    await assertAuth0ReadyForLogin(page);
    if (new URL(page.url()).origin === appOrigin) {
      break;
    }
    await page.waitForTimeout(500);
  }
  if (new URL(page.url()).origin !== appOrigin) {
    await assertAuth0ReadyForLogin(page);
    throw new Error(`Did not return to app after login (URL: ${page.url()})`);
  }
}

async function extractAccessToken(page: import("@playwright/test").Page): Promise<string> {
  const token = await page.evaluate(() => {
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (!key || !key.includes("auth0spajs")) continue;
      const raw = localStorage.getItem(key);
      if (!raw) continue;
      try {
        const parsed = JSON.parse(raw) as { body?: { access_token?: string; client_id?: string } };
        if (parsed.body?.access_token) {
          return parsed.body.access_token;
        }
      } catch {
        /* next key */
      }
    }
    return null;
  });
  if (!token) {
    throw new Error("Could not read Auth0 access_token from localStorage after login");
  }
  return token;
}

setup("authenticate via Auth0", async ({ page }) => {
  const email = requireEnv("E2E_AUTH0_EMAIL");
  const password = requireEnv("E2E_AUTH0_PASSWORD");

  fs.mkdirSync(authDir, { recursive: true });
  await auth0Login(page, email, password);

  await expect(page.getByRole("button", { name: "Sign in" })).not.toBeVisible();
  await expect(page.getByRole("link", { name: "Mail" })).toBeVisible({ timeout: 60_000 });

  const accessToken = await extractAccessToken(page);
  fs.writeFileSync(tokenFile, JSON.stringify({ access_token: accessToken }, null, 2));
  await page.context().storageState({ path: authFile });
});
