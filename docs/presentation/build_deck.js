// Builds requirements/final-presentation.pptx (plain style: white background, black text).
//   cd docs/presentation && npm install && node build_deck.js
// Performance slides read docs/perf/loadtest-<label>.csv and docs/perf/hpa-replicas-cloud.csv,
// produced by scripts/loadtest/loadtest.py against the cloud deployment.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const SHOTS = path.join(ROOT, "docs", "screenshots");
const PERF = path.join(ROOT, "docs", "perf");
const OUT = path.join(ROOT, "requirements", "final-presentation.pptx");
const APP_URL = "https://168.144.14.70.nip.io";

const RUN_BASE = { label: "cloud-1-replica", name: "1 replica" };
const RUN_HPA = { label: "cloud-hpa", name: "Autoscaled (pods + nodes)" };

const C = {
  text: "000000",
  muted: "595959",
  border: "BFBFBF",
  fillSoft: "F2F2F2",
  white: "FFFFFF",
  series2: "A6A6A6",
};
const FONT = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.author = "Peter Kwaterski";
pres.title = "Workplace Assistant - Microservices Final Project";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

const W = 13.333;
const M = 0.6;

pres.defineSlideMaster({ title: "PLAIN", background: { color: C.white }, objects: [] });
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.white },
  objects: [
    { text: { text: "Workplace Assistant · Peter Kwaterski", options: { x: M, y: 7.0, w: 6, h: 0.3, fontFace: FONT, fontSize: 10, color: C.muted, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontFace: FONT, fontSize: 10, color: C.muted, align: "right" },
});

// ---------- helpers ----------
const text = (slide, value, opts) => slide.addText(value, { fontFace: FONT, color: C.text, margin: 0, isTextBox: true, ...opts });

function title(slide, t, sub) {
  text(slide, t, { x: M, y: 0.4, w: W - 2 * M, h: 0.75, fontSize: 34, bold: true });
  if (sub) text(slide, sub, { x: M, y: 1.12, w: W - 2 * M, h: 0.45, fontSize: 16, color: C.muted });
}
function box(slide, x, y, w, h, fill = C.white) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: C.border, width: 1 } });
}
function chip(slide, x, y, w, h, label, size = 13) {
  box(slide, x, y, w, h);
  text(slide, label, { x, y, w, h, fontSize: size, bold: true, align: "center", valign: "middle", margin: 2 });
}
function twoLine(slide, x, y, w, h, head, sub) {
  box(slide, x, y, w, h);
  text(slide, [{ text: head, options: { bold: true, fontSize: 13, breakLine: true } }, { text: sub, options: { fontSize: 11, color: C.muted } }],
    { x, y, w, h, align: "center", valign: "middle", margin: 2 });
}
function numberBadge(slide, x, y, d, n, size = 18) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: C.white }, line: { color: C.text, width: 1.5 } });
  text(slide, String(n), { x, y, w: d, h: d, fontSize: size, bold: true, align: "center", valign: "middle" });
}
function bullets(items, size = 15) {
  return items.map((t, i) => ({ text: t, options: { bullet: { indent: 18 }, paraSpaceAfter: 8, fontSize: size, breakLine: i < items.length - 1 } }));
}
function listCard(slide, x, y, w, h, head, items, size = 14) {
  box(slide, x, y, w, h);
  text(slide, head, { x: x + 0.3, y: y + 0.25, w: w - 0.6, h: 0.45, fontSize: 19, bold: true });
  if (items.length) text(slide, bullets(items, size), { x: x + 0.3, y: y + 0.85, w: w - 0.6, h: h - 1.05, valign: "top" });
}
function stat(slide, x, y, w, h, value, label) {
  box(slide, x, y, w, h);
  text(slide, value, { x, y: y + 0.1, w, h: h * 0.55, fontSize: 38, bold: true, align: "center", valign: "middle" });
  text(slide, label, { x: x + 0.15, y: y + h * 0.58, w: w - 0.3, h: h * 0.38, fontSize: 13, color: C.muted, align: "center", valign: "top" });
}
function shot(slide, file, x, y, w) {
  const p = path.join(SHOTS, file);
  if (!fs.existsSync(p)) return;
  const h = w * (900 / 1600);
  slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: C.white }, line: { color: C.border, width: 1 } });
  slide.addImage({ path: p, x, y, w, h, altText: file.replace(".png", "") + " screenshot" });
}
function captionedShot(slide, file, caption, x, y, w, pxW, pxH) {
  const p = path.join(SHOTS, file);
  text(slide, caption, { x, y, w, h: 0.25, fontSize: 11, bold: true, color: C.muted });
  const h = w * (pxH / pxW);
  if (fs.existsSync(p)) {
    slide.addShape(pres.shapes.RECTANGLE, { x, y: y + 0.27, w, h, fill: { color: C.white }, line: { color: C.border, width: 1 } });
    slide.addImage({ path: p, x, y: y + 0.27, w, h, altText: caption });
  }
  return y + 0.27 + h;
}
function readCsv(file) {
  const p = path.join(PERF, file);
  if (!fs.existsSync(p)) return null;
  const [head, ...rows] = fs.readFileSync(p, "utf8").trim().split(/\r?\n/);
  const keys = head.split(",");
  return rows.map(r => Object.fromEntries(r.split(",").map((v, i) => [keys[i], v === "" || isNaN(+v) ? v : +v])));
}
const chartBase = {
  titleFontFace: FONT, titleFontSize: 14, titleColor: C.text, showTitle: true,
  catAxisLabelColor: C.muted, valAxisLabelColor: C.muted, catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT,
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, catAxisTitleFontSize: 11, catAxisTitleColor: C.muted, valAxisTitleFontSize: 11, valAxisTitleColor: C.muted,
  valGridLine: { color: "E0E0E0", size: 0.75 }, catGridLine: { style: "none" },
  legendPos: "b", legendFontFace: FONT, legendFontSize: 11, legendColor: C.text,
  chartColors: [C.text, C.series2],
};

// =====================================================================
// 1. Title
// =====================================================================
{
  const s = pres.addSlide({ masterName: "PLAIN" });
  text(s, "Workplace Assistant", { x: M, y: 2.2, w: 11, h: 1.1, fontSize: 54, bold: true });
  text(s, "An agentic microservices platform that triages email, Teams and GitHub for you", { x: M, y: 3.3, w: 11, h: 0.6, fontSize: 22, color: C.muted });
  text(s, "Peter Kwaterski  ·  Microservices Final Project  ·  December 2026", { x: M, y: 4.4, w: 11, h: 0.4, fontSize: 16 });
  ["9 services", "Kafka", "Kubernetes", "LLM agent", "MCP"].forEach((t, i) => chip(s, M + i * 1.75, 5.4, 1.6, 0.45, t));
  s.addNotes("Introduce the project: a proactive workplace assistant. It connects to the places work actually happens (Gmail/Outlook, Teams, GitHub), uses an LLM agent to sort and draft, and remembers context over time. Built as nine microservices plus a React frontend, deployed on Kubernetes.");
}

// =====================================================================
// 2. Problem / solution
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Work is scattered across too many inboxes", "Email, Teams, GitHub and Slack each bury their own notifications");
  const cw = (W - 2 * M - 0.6) / 3;
  [
    ["Cross-platform", "Google, Microsoft and GitHub accounts connect through OAuth. Slack and other tools plug in as MCP servers the agent can call."],
    ["Persistent memory", "Durable facts about people, preferences and projects are extracted from threads, embedded with pgvector, and fed back into every prompt."],
    ["Autonomous workflows", "System and user-written workflows react to events: classify mail, draft replies, file junk, write a morning briefing."],
  ].forEach(([h, b], i) => {
    const x = M + i * (cw + 0.3);
    box(s, x, 1.9, cw, 3.4);
    numberBadge(s, x + 0.3, 2.2, 0.55, i + 1);
    text(s, h, { x: x + 0.3, y: 2.95, w: cw - 0.6, h: 0.45, fontSize: 19, bold: true });
    text(s, b, { x: x + 0.3, y: 3.45, w: cw - 0.6, h: 1.7, fontSize: 14, valign: "top" });
  });
  text(s, [
    { text: "Compared with Copilot, Gemini for Workspace, Glean and Slackbot: ", options: { bold: true } },
    { text: "this works across vendors instead of inside one suite." },
  ], { x: M, y: 5.7, w: W - 2 * M, h: 0.6, fontSize: 16 });
  s.addNotes("From the proposal: the three differentiators are cross-platform integration, persistent memory with context, and autonomous workflows. I also wanted hands-on experience building an LLM/agent system, since my ML background is traditional/deep learning.");
}

// =====================================================================
// 3. Architecture
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Architecture", "One public gateway, nine services, one database each, Kafka between them");
  chip(s, M, 1.85, 2.0, 0.7, "React SPA\n(Bun)");
  chip(s, M + 2.6, 1.85, 2.3, 0.7, "API Gateway\nAuth0 JWT · admin stats", 12);
  chip(s, M, 2.85, 2.0, 0.5, "Auth0", 12);
  s.addShape(pres.shapes.LINE, { x: M + 2.0, y: 2.2, w: 0.6, h: 0, line: { color: C.text, width: 1.25, endArrowType: "triangle" } });
  s.addShape(pres.shapes.LINE, { x: M + 4.9, y: 2.2, w: 0.7, h: 0, line: { color: C.text, width: 1.25, endArrowType: "triangle" } });
  text(s, "REST", { x: M + 4.9, y: 1.85, w: 0.7, h: 0.3, fontSize: 10, color: C.muted, align: "center" });
  const svcs = [
    ["email-api", "drafts · outbox"], ["email-sync", "Gmail/Graph webhooks"], ["connection-service", "OAuth token vault"],
    ["agent-orchestrator", "LLM · tools · MCP"], ["context-service", "memory · pgvector"], ["teams-api / sync", "Microsoft Graph"],
    ["github-service", "issues · webhooks"],
  ];
  const gx = M + 5.6, gy = 1.6, cw = 2.25, ch = 0.85, gap = 0.18;
  svcs.forEach(([n, d], i) => twoLine(s, gx + (i % 3) * (cw + gap), gy + Math.floor(i / 3) * (ch + gap), cw, ch, n, d));
  text(s, "Provider webhooks → sync workers → Kafka → agent → back to services over REST", { x: M, y: 3.55, w: 4.9, h: 1.1, fontSize: 14, italic: true, color: C.muted });
  box(s, M, 4.95, W - 2 * M, 0.6, C.fillSoft);
  text(s, "Kafka (Redpanda) · transactional outbox · mail.message.ingested · teams.message.ingested · github.issue.ingested · mail.draft.send · context.facts.proposed · mailbox.connection.changed",
    { x: M + 0.2, y: 4.95, w: W - 2 * M - 0.4, h: 0.6, fontSize: 12, valign: "middle" });
  const bot = [["6 × Postgres", "one per service, pgvector for memory"], ["OpenAI", "gpt-4.1-mini · embeddings"], ["Prometheus · Grafana", "metrics from every service"], ["Jaeger · OTel", "distributed traces"]];
  const bw = (W - 2 * M - 3 * 0.3) / 4;
  bot.forEach(([n, d], i) => twoLine(s, M + i * (bw + 0.3), 5.85, bw, 0.85, n, d));
  s.addNotes("The frontend only talks to the API gateway, which validates Auth0 JWTs and forwards user identity downstream. Each service owns its own Postgres. Writes that other services care about go through a transactional outbox to Kafka, so an email being stored and the event being published can't disagree. The orchestrator is the agent: it consumes ingest events, calls the LLM with memory context, and calls back into the services through tools.");
}

// =====================================================================
// 4. Requirements scorecard
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Requirements scorecard", "All four minimum requirements plus six of the additional ones");
  const head = t => ({ text: t, options: { bold: true, fill: { color: C.fillSoft } } });
  const ok = { text: "Met", options: { bold: true, align: "center" } };
  const rows = [
    ["Services with multiple endpoints + consuming app", "9 FastAPI services, ~100 endpoints; React SPA over REST; Kafka between services"],
    ["Containerized on a cloud platform", "Every service is a Docker image on GHCR, running on DigitalOcean Kubernetes"],
    ["Access control on endpoints", "Auth0 RS256 JWT on all user routes; admin:statistics permission; cron and internal secrets"],
    ["Per-endpoint usage stats via admin endpoint", "GET /admin/statistics: request count, status codes, error rate, p50/p95 for all 9 services"],
    ["Kubernetes orchestration", "Kustomize manifests, StatefulSets, Ingress with TLS, pod + node autoscaling"],
    ["Containerized storage", "6 Postgres StatefulSets (pgvector) on block storage"],
    ["Event streaming", "Redpanda (Kafka API), 6 active topics, outbox + DLQ"],
    ["ML service · agent", "OpenAI classification, drafting, embeddings; tool-calling agent with MCP"],
    ["Testing and monitoring", "289 pytest tests, Playwright e2e, CI; Prometheus, Grafana, Jaeger"],
  ].map(([a, b]) => [{ text: a, options: { bold: true } }, { text: b }, ok]);
  s.addTable([[head("Requirement"), head("How this project meets it"), head("")], ...rows], {
    x: M, y: 1.75, w: W - 2 * M, colW: [3.9, 7.3, 0.93], fontFace: FONT, fontSize: 13, color: C.text, valign: "middle",
    border: { type: "solid", color: C.border, pt: 0.75 }, fill: { color: C.white }, rowH: 0.47, margin: [0.04, 0.1, 0.04, 0.1],
  });
  s.addNotes("Walk through the rubric. Minimum: multiple services and endpoints consumed by the frontend; cloud deployment on DigitalOcean Kubernetes; Auth0 access control with an admin permission; per-endpoint statistics exposed at /admin/statistics. Additional: Kubernetes, containerized Postgres, Kafka, ML/LLM, an agent, and testing plus monitoring.");
}

// =====================================================================
// 5. Event flow
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "What happens when an email arrives", "Event-driven: no service waits on the LLM except the one that needs it");
  const steps = [
    ["Push", "Gmail Pub/Sub or Graph webhook hits email-sync"],
    ["Store", "Message saved; outbox row written in the same transaction"],
    ["Publish", "Relay emits mail.message.ingested to Kafka"],
    ["Classify", "Orchestrator + memory context: junk, needs attention or draft-ready"],
    ["Act", "Moves mail, drafts a reply, proposes new memory facts"],
    ["Review", "User edits the draft and sends; mail.draft.send delivers it"],
  ];
  const sw = (W - 2 * M - 5 * 0.2) / 6;
  steps.forEach(([h, d], i) => {
    const x = M + i * (sw + 0.2);
    numberBadge(s, x + sw / 2 - 0.4, 2.0, 0.8, i + 1, 24);
    if (i < steps.length - 1) s.addShape(pres.shapes.LINE, { x: x + sw / 2 + 0.45, y: 2.4, w: sw + 0.2 - 0.9, h: 0, line: { color: C.border, width: 1.5, endArrowType: "triangle" } });
    text(s, h, { x, y: 3.0, w: sw, h: 0.45, fontSize: 18, bold: true, align: "center" });
    text(s, d, { x, y: 3.5, w: sw, h: 1.4, fontSize: 14, align: "center", valign: "top" });
  });
  box(s, M, 5.25, W - 2 * M, 1.2, C.fillSoft);
  text(s, [
    { text: "Same pattern for Teams and GitHub. ", options: { bold: true } },
    { text: "teams.message.ingested and github.issue.ingested run through the same agent. User-defined workflows hook in by trigger type, so new behaviour is a workflow, not a new service." },
  ], { x: M + 0.3, y: 5.25, w: W - 2 * M - 0.6, h: 1.2, fontSize: 15, valign: "middle" });
  s.addNotes("Steps 1 to 3 are plain data plumbing and are fast. Steps 4 and 5 are the agent. Because Kafka decouples them, a slow LLM call never blocks webhook handling, and a crash replays from the topic. Sending a reply is also async: the API enqueues a send, the sync worker delivers it, and failures go to a DLQ.");
}

// =====================================================================
// 6-8. Demo screenshots
// =====================================================================
function demoSlide(t, sub, file, points, notes) {
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, t, sub);
  shot(s, file, M, 1.8, 8.3);
  text(s, bullets(points, 15), { x: M + 8.7, y: 1.8, w: W - 2 * M - 8.7, h: 4.7, valign: "top" });
  s.addNotes(notes);
}
demoSlide("Reply assistant", "Mail from every connected account in one inbox, with an AI draft in the composer", "mail-reply.png", [
  "Agent sorts mail into Review, Needs attention and Junk",
  "Draft reply writes a reply from the thread plus memory",
  "Edit recipients, subject and body before sending",
  "Send is queued through Kafka and the status is polled",
], "Demo: open a thread, click Draft reply. The draft is addressed to the right person (never yourself), uses memory about the sender, and has no placeholder sign-offs. Editing then Send queues it; the status flips to sent when email-sync delivers it.");
demoSlide("Workflows and MCP", "Natural-language skills compile into tool steps", "workflows.png", [
  "System workflows: email triage, Teams triage, daily briefing",
  "Write a new one in plain English; the LLM compiles it to steps",
  "Triggers: email, Teams or GitHub ingest, schedule, or manual",
  "MCP servers (GitHub, Slack, custom SSE) add tools the agent can call",
], "Workflows are stored per user. Compile turns instructions into a validated list of tool calls from the registry; Test run executes it against a chosen email. MCP connections are tested on save and their tools are listed for the compiler.");
demoSlide("Memory and briefing", "The assistant remembers what matters and summarises your morning", "memory.png", [
  "Facts are proposed by the agent over Kafka and stored with embeddings",
  "Similar facts are retrieved into every prompt (pgvector)",
  "Users can review, deactivate or add memory in plain English",
  "The daily briefing combines mailbox stats, memory and open items",
], "Memory is the context-service: facts arrive on context.facts.proposed, are de-duplicated and filtered, and are embedded with text-embedding-3-small. Retrieval is per-user nearest-neighbour search.");

// =====================================================================
// 9. Access control + statistics
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Access control and usage statistics", "Every endpoint on every service is counted; only admins can read the counts");
  const rows = [
    ["No token", "GET /emails/", "401"],
    ["Valid user token", "GET /emails/", "200"],
    ["User token", "GET /admin/statistics", "403"],
    ["Token with admin:statistics", "GET /admin/statistics", "200"],
    ["Cron secret", "POST /cron/workflows/run", "200"],
  ].map(r => r.map((c, j) => ({ text: c, options: { bold: j === 2, align: j === 2 ? "center" : "left" } })));
  rows.unshift(["Caller", "Request", "Result"].map(t => ({ text: t, options: { bold: true, fill: { color: C.fillSoft } } })));
  s.addTable(rows, { x: M, y: 1.8, w: 5.9, colW: [2.5, 2.5, 0.9], fontFace: FONT, fontSize: 13, color: C.text, rowH: 0.5, border: { type: "solid", color: C.border, pt: 0.75 }, margin: [0.04, 0.1, 0.04, 0.1], valign: "middle" });
  text(s, bullets([
    "Auth0 RS256 tokens checked against the tenant JWKS (audience + issuer)",
    "Admin role via Auth0 RBAC permission",
    "Internal routes protected by a shared service secret",
  ], 14), { x: M, y: 5.0, w: 5.9, h: 1.7, valign: "top" });
  const code = [
    "GET /admin/statistics?window=24h",
    "{",
    '  "services": [{ "service_id": "api-gateway",',
    '    "endpoints": [{',
    '      "route": "/emails/", "method": "GET",',
    '      "request_count": 1843,',
    '      "status_counts": {"200": 1840, "401": 3},',
    '      "error_rate": 0.0016,',
    '      "latency_ms": {"p50": 18, "p95": 44}',
    "  }] }, … 8 more services ]",
    "}",
  ].join("\n");
  box(s, 7.0, 1.8, W - M - 7.0, 3.6, C.fillSoft);
  text(s, code, { x: 7.25, y: 1.95, w: W - M - 7.5, h: 3.3, fontFace: "Courier New", fontSize: 12, valign: "top" });
  text(s, "Each service exports Prometheus counters and histograms; the gateway turns PromQL into this per-endpoint report.", { x: 7.0, y: 5.6, w: W - M - 7.0, h: 0.9, fontSize: 14, italic: true, color: C.muted });
  s.addNotes("Live: call /admin/statistics with my normal token and get 403, then with the admin token and get the report. The counts come from Prometheus, which scrapes /metrics on all nine services, so this covers every endpoint, not just the gateway's.");
}

// =====================================================================
// 9b. Admin pages
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Admin and monitoring pages", "Live screenshots from the production cluster");
  const lw = 6.2, rx = M + lw + 0.35, rw = W - M - rx, gap = 0.15;
  let y = captionedShot(s, "admin-statistics-crop.png", "Admin page (/admin): GET /admin/statistics, admins only", M, 1.6, lw, 1152, 574);
  captionedShot(s, "grafana-services-crop.png", "Grafana: request rate per service", M, y + gap, lw, 1600, 330);
  y = captionedShot(s, "grafana-gateway-crop.png", "Grafana: gateway request rate, 5xx rate, p95 latency", rx, 1.6, rw, 1600, 620);
  captionedShot(s, "prometheus-targets-crop.png", "Prometheus: all 9 services scraped and up", rx, y + gap, rw, 1600, 620);
  s.addNotes("The Admin tab only appears for accounts with the Auth0 permission admin:statistics, and the gateway enforces it (403 otherwise). It shows per-service totals and, for every endpoint, request count, status codes, error rate and p50/p95 latency, all computed from Prometheus. Grafana and Prometheus are the operator views of the same metrics. The Grafana 5xx panel is empty because there were no server errors in the window.");
}

// =====================================================================
// 10. Cloud deployment
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Deployed on Kubernetes", `DigitalOcean Kubernetes · ${APP_URL.replace("https://", "")}`);
  const stats = [["2→3", "nodes (2 vCPU / 4 GB), cluster autoscaler"], ["21", "workloads · 22 pods at rest"], ["1→8", "HPA replicas: gateway, email API, connections"], ["~$65", "per month, covered by student credit"]];
  const sw = (W - 2 * M - 3 * 0.3) / 4;
  stats.forEach(([n, l], i) => stat(s, M + i * (sw + 0.3), 1.8, sw, 1.6, n, l));
  text(s, bullets([
    "Kustomize base + small DigitalOcean overlay (storage class, image registry)",
    "Deployments for stateless services, StatefulSets for Postgres and Redpanda",
    "ingress-nginx + Let's Encrypt TLS: / → frontend, /api → gateway, /webhooks → sync workers",
    "Images pushed to GHCR; one script deploys and waits for every rollout",
  ], 15), { x: M, y: 3.8, w: 7.2, h: 2.8, valign: "top" });
  listCard(s, M + 7.6, 3.8, W - 2 * M - 7.6, 2.7, "Why DigitalOcean", []);
  text(s, "No control-plane fee (GKE and EKS charge for it), amd64 nodes so the same images run locally and in the cloud, and the GitHub Student Pack credit pays for the whole semester.",
    { x: M + 7.9, y: 4.45, w: W - 2 * M - 8.2, h: 1.9, fontSize: 14, valign: "top" });
  s.addNotes(`Live at ${APP_URL}. Deployment is three scripts: create the cluster (ingress-nginx, metrics-server, cert-manager), build and push images to GHCR, then deploy (kubectl apply -k and wait for every rollout). The same manifests would run on GKE or AKS with a different overlay.`);
}

// =====================================================================
// 11. Performance under load
// =====================================================================
const base = readCsv(`loadtest-${RUN_BASE.label}.csv`);
const hpa = readCsv(`loadtest-${RUN_HPA.label}.csv`);
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Performance under load", "Same ramp (1 → 100 concurrent users) against the cloud deployment, with and without autoscaling");
  const runs = [[RUN_BASE, base], [RUN_HPA, hpa]].filter(([, rows]) => rows);
  if (runs.length) {
    const users = runs[0][1].map(r => String(r.users));
    s.addChart(pres.charts.LINE, runs.map(([r, rows]) => ({ name: r.name, labels: users, values: rows.map(x => Math.round(x.p95_ms)) })), {
      ...chartBase, x: M, y: 1.75, w: 6.0, h: 4.6, title: "p95 latency (ms)", lineSize: 2.25, lineDataSymbolSize: 7,
      catAxisTitle: "concurrent users", showCatAxisTitle: true, showLegend: true,
    });
    s.addChart(pres.charts.BAR, runs.map(([r, rows]) => ({ name: r.name, labels: users, values: rows.map(x => Math.round(x.throughput_rps)) })), {
      ...chartBase, x: M + 6.3, y: 1.75, w: W - 2 * M - 6.3, h: 4.6, barDir: "col", barGrouping: "clustered", title: "Throughput (requests / s)",
      showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 10, dataLabelColor: C.text, dataLabelFontFace: FONT,
      catAxisTitle: "concurrent users", showCatAxisTitle: true, showLegend: true,
    });
    const reqs = runs.reduce((a, [, rows]) => a + rows.reduce((b, x) => b + x.requests, 0), 0);
    const errs = runs.reduce((a, [, rows]) => a + rows.reduce((b, x) => b + x.errors, 0), 0);
    text(s, `${reqs.toLocaleString("en-US")} requests, ${errs} errors. Authenticated GET /accounts and GET /emails/ through TLS ingress → gateway → email-api / connection-service → Postgres; 20 s per level, client outside the cluster.`,
      { x: M, y: 6.45, w: W - 2 * M, h: 0.45, fontSize: 12, color: C.muted });
  }
  s.addNotes("scripts/loadtest/loadtest.py runs closed-loop virtual users that send authenticated GETs back to back. Run 1 pins the gateway, email-api and connection-service HPAs to one replica; run 2 lets them scale (up to 8) and lets the node pool grow from 2 to 3 nodes. Scaling helps most between 10 and 50 users; at 100 users both runs hit the same ceiling, most likely node CPU and the single Postgres instances.");
}

// =====================================================================
// 12. Autoscaling
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Autoscaling in action", "Pods scale on CPU (HPA, target 70%); when they no longer fit, the cluster adds a node");
  const reps = readCsv("hpa-replicas-cloud.csv");
  if (base && hpa) {
    const peak = rows => Math.max(...rows.map(r => r.throughput_rps));
    const at = (rows, u, k) => rows.find(r => r.users === u)[k];
    const firstAt = (col, n) => (reps || []).find(r => r[col] >= n)?.t_seconds;
    const maxOf = col => Math.max(...(reps || []).map(r => r[col] || 0));
    const stats = [
      [`${(peak(hpa) / peak(base)).toFixed(2)}×`, `peak throughput (${Math.round(peak(base))} → ${Math.round(peak(hpa))} req/s)`],
      [`${Math.round((1 - at(hpa, 50, "p50_ms") / at(base, 50, "p50_ms")) * 100)}%`, `lower median latency at 50 users (${Math.round(at(base, 50, "p50_ms"))} → ${Math.round(at(hpa, 50, "p50_ms"))} ms)`],
      [`${firstAt("nodes", 3) ?? "?"} s`, `until the cluster autoscaler added node ${maxOf("nodes")}; pods peaked at ${maxOf("api_gateway")} per service`],
    ];
    stats.forEach(([v, l], i) => stat(s, M, 1.8 + i * 1.6, 3.9, 1.4, v, l));
  }
  if (reps) {
    const labels = reps.map(r => String(r.t_seconds));
    const series = [["api-gateway", "api_gateway"], ["email-api", "email_api"], ["connection-service", "connection_service"]]
      .filter(([, k]) => k in reps[0])
      .map(([name, k]) => ({ name, labels, values: reps.map(r => r[k] || 0) }));
    s.addChart(pres.charts.LINE, series, {
      ...chartBase, x: M + 4.3, y: 1.8, w: W - 2 * M - 4.3, h: 3.6, title: "Ready pods per service under sustained load (100 users)",
      chartColors: [C.text, "7F7F7F", "BFBFBF"], lineSize: 2, lineDataSymbolSize: 5,
      catAxisTitle: "seconds since load started", showCatAxisTitle: true, showLegend: true,
      valAxisMinVal: 0, valAxisMajorUnit: 1, catAxisLabelFrequency: 4,
    });
  }
  text(s, bullets([
    "The HPAs asked for 6 pods each; only 4 fit on 3 nodes, and the account's 3-droplet limit capped the node pool",
    "At 100 users both runs hit the same ceiling: node CPU and one Postgres per service, not pod count",
  ], 14), { x: M + 4.3, y: 5.55, w: W - 2 * M - 4.3, h: 1.2, valign: "top" });
  s.addNotes("The timeline was recorded with kubectl every 10 seconds while 100 users hammered the API. Pods scaled first; when new pods could not be scheduled, the DigitalOcean cluster autoscaler added a third node (the account limit). Next steps would be a higher droplet limit and read replicas or connection pooling for Postgres.");
}

// =====================================================================
// 13. Testing + observability
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Testing and observability", "Bugs were found by tests and traces, not by guessing");
  [["289", "unit + integration tests (pytest)"], ["15", "Playwright end-to-end tests"], ["9", "services traced in Jaeger"]].forEach(([n, l], i) => {
    const y = 1.8 + i * 1.6;
    box(s, M, y, 3.9, 1.35);
    text(s, n, { x: M + 0.25, y, w: 1.6, h: 1.35, fontSize: 40, bold: true, valign: "middle" });
    text(s, l, { x: M + 1.85, y, w: 1.9, h: 1.35, fontSize: 14, valign: "middle" });
  });
  shot(s, "jaeger.png", M + 4.4, 1.8, W - 2 * M - 4.4);
  text(s, "GitHub Actions runs every service's tests and a full-stack observability smoke test on each push.", { x: M + 4.4, y: 6.4, w: W - 2 * M - 4.4, h: 0.4, fontSize: 13, italic: true, color: C.muted });
  s.addNotes("Shared observability package: every FastAPI service gets Prometheus metrics and OpenTelemetry tracing with one call. Jaeger traces showed that load-test time was being spent in the gateway, not in the downstream services.");
}

// =====================================================================
// 14. Post-mortem
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Post-mortem", "What worked, what hurt, and what I would do differently");
  const cw = (W - 2 * M - 0.6) / 3;
  listCard(s, M, 1.8, cw, 3.4, "Went well", [
    "Outbox + Kafka made the pipeline reliable and replayable",
    "One shared observability package for every service",
    "Per-service databases kept boundaries honest",
    "MCP gave the agent new tools with no new code",
  ]);
  listCard(s, M + cw + 0.3, 1.8, cw, 3.4, "Hard parts", [
    "OAuth for three providers: redirect URIs, scopes, tenant settings",
    "Provider webhooks need a public URL, so local dev can't receive them",
    "LLM output is untrusted input: wrong types, placeholders, replies to self",
    "A React effect silently wiped generated drafts",
  ]);
  listCard(s, M + 2 * (cw + 0.3), 1.8, cw, 3.4, "Next time", [
    "Deploy to the cluster early; webhooks and OAuth only work there",
    "Load test from the start; per-request HTTP clients cost a lot of CPU",
    "Validate every LLM response against a schema",
    "Fewer services at first, then split",
  ]);
  s.addNotes("Concrete bugs from the last week: drafts disappeared because an effect depended on an array rebuilt every render; the LLM sometimes returned recipient lists or addressed the reply to me; the gateway opened a new HTTP client per request; the cloud load balancer and ingress disagreed about PROXY protocol. All fixed, and the draft bug now has a regression e2e test.");
}

// =====================================================================
// 15. Feedback (left for the author)
// =====================================================================
{
  const s = pres.addSlide({ masterName: "CONTENT" });
  title(s, "Feedback on the assignment");
  const cw = (W - 2 * M - 0.3) / 2;
  [["What worked", M], ["Suggestions", M + cw + 0.3]].forEach(([h, x]) => {
    listCard(s, x, 1.6, cw, 3.2, h, []);
    text(s, [{ text: "", options: { bullet: { indent: 18 } } }], { x: x + 0.3, y: 2.45, w: cw - 0.6, h: 2.1, fontSize: 15, valign: "top" });
  });
  s.addNotes("Your feedback on the assignment.");
}

// =====================================================================
// 16. Close
// =====================================================================
{
  const s = pres.addSlide({ masterName: "PLAIN" });
  text(s, "Questions?", { x: M, y: 2.4, w: 10, h: 1.1, fontSize: 54, bold: true });
  text(s, APP_URL, { x: M, y: 3.6, w: 11, h: 0.5, fontSize: 20 });
  text(s, "github.com/PeterKwaterski/microservices-final", { x: M, y: 4.15, w: 11, h: 0.5, fontSize: 20 });
  text(s, "README: install steps, API reference and use cases  ·  deploy/k8s: cluster setup", { x: M, y: 4.8, w: 11, h: 0.5, fontSize: 16, color: C.muted });
  s.addNotes("Offer a live demo of generating and sending a reply, and of the admin statistics endpoint.");
}

pres.writeFile({ fileName: OUT, compression: true }).then(f => console.log("wrote", f));
