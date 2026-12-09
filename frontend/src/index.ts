import { file } from "bun";
import { serve } from "bun";
import index from "./index.html";

const GATEWAY_URL = process.env.GATEWAY_URL ?? "http://localhost:8080";
const isProd = process.env.NODE_ENV === "production";

function runtimeEnvScript(): Response {
  const payload = {
    PUBLIC_API_BASE: process.env.PUBLIC_API_BASE ?? "/api",
    PUBLIC_AUTH0_DOMAIN: process.env.PUBLIC_AUTH0_DOMAIN ?? "",
    PUBLIC_AUTH0_CLIENT_ID: process.env.PUBLIC_AUTH0_CLIENT_ID ?? "",
    PUBLIC_AUTH0_AUDIENCE: process.env.PUBLIC_AUTH0_AUDIENCE ?? "",
  };
  return new Response(`window.__ENV__=${JSON.stringify(payload)};`, {
    headers: { "Content-Type": "application/javascript; charset=utf-8" },
  });
}

async function proxyApi(req: Request): Promise<Response> {
  const url = new URL(req.url);
  const targetPath = url.pathname.replace(/^\/api/, "") || "/";
  const target = new URL(targetPath + url.search, GATEWAY_URL);
  const headers = new Headers(req.headers);
  headers.delete("host");
  const init: RequestInit = {
    method: req.method,
    headers,
    redirect: "manual",
  };
  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = req.body;
  }
  return fetch(target.toString(), init);
}

async function serveProductionAsset(req: Request): Promise<Response> {
  const url = new URL(req.url);
  let path = url.pathname;
  if (path === "/") path = "/index.html";
  const asset = file(`./dist${path}`);
  if (await asset.exists()) {
    return new Response(asset);
  }
  return new Response(file("./dist/index.html"));
}

const server = serve({
  port: Number(process.env.PORT ?? 3000),
  hostname: process.env.HOST ?? "0.0.0.0",
  routes: {
    "/api/*": proxyApi,
    "/env.js": runtimeEnvScript,
    "/*": isProd ? serveProductionAsset : index,
  },

  development: !isProd && {
    hmr: true,
    console: true,
  },
});

console.log(`Server running at ${server.url}`);
